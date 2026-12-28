"""Fixed-policy sensitivity. Error cost and prices share the original loss units."""
from itertools import product
from collections import Counter
from study import BASE,ROOT,csv

MIX={'sample':(1,1,1,1),'low':(4,3,2,1),'high':(1,2,3,4)}
groups=['FL','FH','OL','OH']
with (BASE/'cases.csv').open() as f:
    rows=[r for r in csv.DictReader(f) if r['actual']=='95' and r['arm']=='correct']
assert len(rows)==96 and all((r['alert_route'],r['clear_route'])==('CHECK','DIRECT') for r in rows)
assert all(x==24 for x in Counter(r['group'] for r in rows).values())

def masses(weights):
    mass=Counter()
    for r in rows:
        weight=weights[groups.index(r['group'])]/(24*sum(weights))
        p=int(r['prior'])/100
        mass[r['initial'],'error']+=weight*p
        mass[r['initial'],'correct']+=weight*(1-p)
    return [mass[a,t] for a in ('DIRECT','CHECK') for t in ('error','correct')]

def savings(m,sens,spec,c,error,overhead):
    de,dc,ve,vc=m
    e=de*sens*(error-c)-dc*(1-spec)*c
    r=vc*spec*c-ve*(1-sens)*(error-c)
    return (0,e-overhead,r-overhead,e+r-overhead)

def run():
    with (ROOT/'economics.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('mix sensitivity specificity price error overhead binding escalation release full optima'.split())
        for name,weights in MIX.items():
            m=masses(weights)
            for i,j,k,d,h in product(range(50,101,5),range(50,101,5),range(5,51,5),(.5,1,2),(0,.01,.025,.05,.075,.10)):
                gains=savings(m,i/100,j/100,k/100,d,h)
                best='+'.join(policy for policy,v in zip(('binding','escalation','release','full'),gains) if abs(v-max(gains))<1e-10)
                w.writerow([name,i,j,k/100,d,h,*[round(v,10) for v in gains],best])
    with (ROOT/'mass.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['mix','direct_wrong','direct_correct','check_wrong','check_correct'])
        for name,weights in MIX.items(): w.writerow([name,*masses(weights)])
if __name__=='__main__':
    run()
