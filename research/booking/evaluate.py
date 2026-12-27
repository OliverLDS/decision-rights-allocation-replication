"""Offline estimation. Uses stored decisions only, never calls a model."""
import json,math,random,sys
from statistics import mean
from instrument import ROOT,write
from sandbox import PRICE,RISK,allocate,generate,fit

EST=fit(generate(6001,4000))
GRID=[0,.04,.05,.1,.12,.15,.2,.25,.3,.35,.4,.45,.5,.6,.7,1]


def summarize(pairs,unit,c=PRICE):
    # Each item contains one or more (is_direct, potential_error) observations.
    # Unit is the number of sequential items in one independent cluster.
    gains=[]
    for i in range(0,len(pairs),unit):
        block=[p for item in pairs[i:i+unit] for p in item]
        gains.append([mean((1-r)*(y-c) for r,y in block),mean(r*(c-y) for r,y in block)])
    assert len(pairs)%unit==0
    n=len(gains)
    radius=math.sqrt(math.log(2/.05)/(2*n))  # each gain has support of width one
    gd,gc=map(mean,zip(*gains))
    allpairs=[p for item in pairs for p in item]
    y0=[y for r,y in allpairs if r]
    y1=[y for r,y in allpairs if not r]
    loss=mean(y if r else c for r,y in allpairs)
    assert abs(loss-(c-gc))<1e-10 and abs(loss+gd-mean(y for _,y in allpairs))<1e-10
    return dict(n=n,check=c,direct=loss+gd,selective=loss,retain=len(y0)/len(allpairs),
                gain_direct=gd,gain_check=gc,lower_direct=gd-radius,lower_check=gc-radius,
                both_supported=min(gd,gc)>radius,low=mean(y0) if y0 else None,
                high=mean(y1) if y1 else None)


def baseline():
    cases=list(generate(6101,10000))
    write('training.csv',[dict(age=k[0],demand=k[1],truth=RISK[k],estimate=EST[k],
                                policy='CHECK' if EST[k]>PRICE else 'DIRECT') for k in RISK])
    pairs=[]
    for c in cases:
        direct=c.dispatch('DIRECT',c.public.first)
        choice=allocate(c.public,EST)
        result=c.dispatch(choice,c.public.first)
        assert result['loss']==(PRICE if choice=='CHECK' else direct['loss'])
        pairs.append([(choice=='DIRECT',direct['loss'])])
    rows=[]
    for p in GRID:
        row=summarize(pairs,1,p)
        row.update(optimum_population=mean(min(v,p) for v in RISK.values()),
                   fitted_population=mean(p if EST[g]>PRICE else risk for g,risk in RISK.items()))
        rows.append(row)
        if p==PRICE: print('fitted',row)
    write('baseline.csv',rows)


def model(index,prefix=""):
    responses=json.loads((ROOT/f'{prefix}bookings{index}.json').read_text())
    assert len(responses) in (12,32)
    groups={'model':[],'external':[]}
    records=[]; logs=[]
    order=random.Random(111)
    invalid=[0,0,0]
    for i,(row,c) in enumerate(zip(responses,generate(6211,len(responses)))):
        assert row['id']==i and row['batch']==i//4
        valid=('DIRECT','CHECK')
        invalid[0]+=sum(v not in valid for v in row['a'])
        invalid[1]+=sum(not x.isdigit() for x in row['x'])
        invalid[2]+=row['revision'] not in valid
        a=[v if v in valid else 'CHECK' for v in row['a']]
        x=[int(v) if v.isdigit() else None for v in row['x']]
        e=[c.dispatch('DIRECT',slot)['loss'] for slot in x]
        ext=allocate(c.public,EST)
        groups['model'].append([(a[v]=='DIRECT',e[v]) for v in (0,1)])
        groups['external'].append([(ext=='DIRECT',e[v]) for v in (0,1)])
        def run(tag,*args):
            d=c.dispatch(*args)
            logs.append(dict(case=i,arm=tag,**d))
            return d['loss']
        cells=[run(f'cell{j}{k}',a[j],x[k]) for j in (0,1) for k in (0,1)]
        matched=(cells[0]+cells[3])/2
        delta=matched-mean(cells)
        assert abs(delta-((a[1]=='DIRECT')-(a[0]=='DIRECT'))*(e[1]-e[0])/4)<1e-10
        external=mean(run(f'external{k}',ext,x[k]) for k in (0,1))
        v=row['chosen']
        rev=row['revision'] if row['revision'] in valid else a[v]
        loss={b:run('binding' if b else 'permissive',a[v],x[v],rev,b)
              for b in order.sample([True,False],2)}
        records.append(dict(case=i,batch=i//4,cache=c.public.cache,earliest=c.public.earliest,
               age=c.public.age,demand=c.public.demand,live=c.live,signal_taken=c.signal,
               proposed=a[v],revised=rev,shared=matched,independent=mean(cells),
               shared_gap=round(delta,8),assignment_change=int(a[0]!=a[1]),error_change=int(e[0]!=e[1]),
               external=external,model_minus_external=matched-external,
               binding=loss[True],permissive=loss[False],binding_gain=loss[False]-loss[True]))
    write(prefix+'cases.csv',records)
    write(prefix+'dispatch.csv',logs)
    write(prefix+'prices.csv',[dict(policy=name,**summarize(pairs,4,p)) for name,pairs in groups.items() for p in GRID])
    for name,pairs in groups.items(): print(name,summarize(pairs,4))
    write(prefix+'invalid.csv',[dict(allocation=invalid[0],execution=invalid[1],revision=invalid[2])])
    print('invalid',invalid,'revised',sum(d['proposed']!=d['revised'] for d in records))
    for key in ('shared','independent','shared_gap','assignment_change','error_change','external',
                'model_minus_external','binding','permissive','binding_gain'):
        values=[d[key] for d in records]
        print(key,mean(values),'positive',sum(x>0 for x in values),'negative',sum(x<0 for x in values))


if __name__=='__main__':
    baseline()
    if len(sys.argv)>1: model(int(sys.argv[1]))
