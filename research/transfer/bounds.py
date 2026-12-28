"""Post hoc identification bounds on the fixed stated-95 strategy.

For missing contingent decisions enumerate the four possible route pairs per
eligible booking. Use the SAME pair under both sensor laws. No independence
assumption is needed for sharp bounds on the additive mean.
"""
from itertools import product
from analyze import M, ROOT, branches, candidates, own_reviews, proposals, save
import csv

def gain(a,p,pair,q):
    # Integer units of 1/50,000. Probabilities p and q are percentages.
    cost=0
    for route,sens in zip(pair,(q,100-q)):
        wrong=p*sens
        correct=(100-p)*(100-sens)
        cost+=5*wrong if route=='DIRECT' else wrong+correct
    return (500*p if a=='DIRECT' else 10000)-cost

def endpoints(a,p,pair):
    high,low=[gain(a,p,pair,q) for q in (95,50)]
    return high,low,high-low

def check():
    out=[]
    own=own_reviews()
    with (ROOT/'comparison.csv').open() as f:
        saved={(r['mode'],int(r['actual'])):float(r['gain'])
               for r in csv.DictReader(f) if r['arm']=='stated95'}
    for mode in ('gpt','common','short'):
        decisions=[pair for j in range(2) for pair in branches(mode,j,95,own)]
        cases=[x for b in range(8) for x in candidates(b,proposals(mode,b))]
        assert len(cases)==len(decisions)==96
        points=[]
        valid=missing=0
        for (a,p,v),pair in zip(cases,decisions):
            valid+=v
            missing+=int(v and not all(pair))
            options=[(a,) if not v else (x,) if x else ('DIRECT','CHECK') for x in pair]
            feasible=[endpoints(a,p,x) for x in product(*options)]
            default=endpoints(a,p,[x if x and v else a for x in pair])
            assert default in feasible
            points.append([(min(values),base,max(values)) for values,base in zip(zip(*feasible),default)])
        for i,label in enumerate(('gain95','gain50','difference')):
            lo,base,hi=[sum(pt[i][k] for pt in points)/(50000*96) for k in range(3)]
            assert lo<=base<=hi
            assert abs(base-(saved[mode,95],saved[mode,50],saved[mode,95]-saved[mode,50])[i])<1e-12
            out.append(dict(mode=mode,eligible=valid,missing_pairs=missing,estimand=label,
                            minimum=lo,default=base,maximum=hi))
    save('bounds.csv',out)

if __name__=='__main__':
    check()
