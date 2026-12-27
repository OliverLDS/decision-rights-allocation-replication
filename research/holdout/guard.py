"""Secondary diagnostic, hold service failure routing fixed across allocators."""
from statistics import mean
from design import COST
from sensitivity import read
from score import write


def run():
    rows=read('test.csv')
    train=read('observed_training.csv')
    fallback={r['group']:r['action'] for r in train}
    out=[]
    for r in rows:
        d=dict(batch=r['batch'],id=r['id'],missing=int(r['invalid']))
        for arm in ('joint','risk','direct','check','learned','available'):
            use=(arm=='direct' or (arm=='available' and fallback[r['group']]=='DIRECT')
                 or (arm in ('joint','learned','risk') and int(r[arm+'_retain'])))
            d[arm]=COST if d['missing'] or not use else float(r['direct'])
        d['disagree']=int(not d['missing'] and r['joint_retain']!=r['risk_retain'])
        out.append(d)
    write('common_guard.csv',out)
    print('Identical guard losses',[(k,mean(r[k] for r in out)) for k in out[0] if k not in ('id','batch')])
    print('Disagreements on usable outputs:',sum(r['disagree'] for r in out))


if __name__=='__main__': run()
