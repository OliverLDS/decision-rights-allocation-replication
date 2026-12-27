"""Offline estimation. Never sends information to a provider."""
import json,csv,math,random
from statistics import mean
from design import SERVICE,ROOT,GROUPS,SPLITS,batches,parse,passes,prompt,RISK,COST
from truth import live_tables,loss


def write(name,rows):
    with (ROOT/name).open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def verified():
    logs=[json.loads(x) for x in (ROOT/'responses.jsonl').read_text().splitlines()]
    records=list(batches())
    screens=[r for r in logs if r['batch']==0 and passes(r['raw'])[0]]
    assert len(screens)==1
    chosen=screens[0]['model']
    for row in logs:
        if SERVICE:
            assert row['provider']==SERVICE and row['model'].endswith('gpt-oss-120b')
            assert row.get('returned') in (None,row['model'])
        else:
            assert row['model'].endswith(':free') and row['cost']==0
        assert row['prompt']==prompt(records[row['batch']])
        if row['batch']: assert row['model']==chosen
    study=sorted([r for r in logs if r['batch']],key=lambda r:r['batch'])
    assert [d['batch'] for d in study]==list(range(1,len(SPLITS))), 'incomplete'
    return study


def dataset():
    study=verified()
    tables=list(live_tables())
    rows=[]
    for data,records in zip(study,list(batches())[1:]):
        b=data['batch']
        for i,(r,(slot,choice),live) in enumerate(zip(records,parse(data['raw']),tables[b]),1):
            y=loss(r,live,slot)
            rows.append(dict(batch=b,id=i,split=SPLITS[b],**r,live=live,slot=slot,choice=choice,
                             eligible=int(slot in r['slots'][1:]),invalid=int(slot is None or choice is None),
                             direct=y,check=COST))
    return rows


def fit(train):
    assert all(r['split']=='train' for r in train)
    rates={g:mean(r['direct'] for r in train if r['group']==g) for g in GROUPS}
    return rates


def analyze():
    rows=dataset()
    write('availability.csv',[dict(batch=r['batch'],id=r['id'],open=' '.join(map(str,r['live']))) for r in rows])
    train=[r for r in rows if r['split']=='train']
    rates=fit(train)
    write('calibration.csv',train)
    print('Training',rates)
    test=[r for r in rows if r['split']=='test']
    for r in test:
        g=r['group']
        for arm,act in [('joint',r['choice']=='DIRECT'),('learned',rates[g]<=COST),('risk',RISK[g]<=COST)]:
            r[arm+'_retain']=int(act)
            r[arm]=r['direct'] if act else COST
        r['gap']=r['joint']-r['learned']
    write('test.csv',test)
    fields=['invalid','eligible','direct','check','joint','learned','risk','joint_retain','learned_retain','risk_retain','gap']
    def summarize(name,group):
        return dict(unit=name,n=len(group),**{k:mean(r[k] for r in group) for k in fields})
    bybatch=[summarize(i,[r for r in test if r['batch']==i]) for i in sorted({r['batch'] for r in test})]
    write('batches.csv',bybatch)
    agg=[summarize('all',test)]+[summarize(g,[r for r in test if r['group']==g]) for g in GROUPS]
    write('summary.csv',agg)
    print(agg[0])
    n=len(bybatch)
    rng=random.Random(130093)
    selections=[rng.choices(range(n),k=n) for _ in range(10000)]
    contrasts=[]
    for a,b in [('joint','learned'),('direct','joint'),('check','joint'),('direct','learned'),('check','learned')]:
        diffs=[r[a]-r[b] for r in bybatch]
        val=mean(diffs)
        boot=sorted(sum(diffs[i] for i in ids)/n for ids in selections)
        primary=a=='joint'
        radius=1.6*math.sqrt(math.log(40)/(2*n)) if primary else math.sqrt(math.log(80)/(2*n))
        contrasts.append(dict(first=a,second=b,estimate=val,bootstrap_low=boot[249],bootstrap_high=boot[9749],
                              lower=val-radius,upper=val+radius if primary else ''))
    write('contrasts.csv',contrasts)
    print('Disagreements',sum(r['joint_retain']!=r['learned_retain'] for r in test))
    print('Invalid train/test',sum(r['invalid'] for r in train),sum(r['invalid'] for r in test))
    print(contrasts[0])


if __name__=='__main__': analyze()
