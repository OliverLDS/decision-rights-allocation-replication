"""Two independent simulation experiments. No network access."""
from collections import defaultdict
from statistics import mean
from random import Random
from sandbox import allocate,generate,fit,PRICE
from instrument import write


def slot(record,note):
    return [t for t in record.cache if t>=record.earliest][note]


def learn(cases,revision):
    errors=defaultdict(list)
    for c in cases:
        for flag in ([int(c.signal)] if revision else [0,1]):
            action=c.public.first if revision else slot(c.public,flag)
            errors[c.public.group,flag].append(int(action!=c.target))
    return {k:'CHECK' if mean(v)>PRICE else 'DIRECT' for k,v in errors.items()}


def contrast(rows):
    return dict(first=mean(x for x,y in rows),second=mean(y for x,y in rows),
                difference=mean(x-y for x,y in rows),
                positive=sum(x>y for x,y in rows),negative=sum(x<y for x,y in rows),
                zero=sum(x==y for x,y in rows))


def run():
    train=list(generate(6001,4000))
    risk=fit(train)
    summary=learn(train,False)
    update=learn(train,True)
    results=[]
    for informed in (False,True):
        pairs=[]
        for c in generate(7194,10000):
            r=c.public
            costs={}
            for j in (0,1):
                a=summary[r.group,j] if informed else allocate(r,risk)
                for k in (0,1):
                    costs[j,k]=c.dispatch(a,slot(r,k))['loss']
            pairs.append(((costs[0,0]+costs[1,1])/2,mean(costs.values())))
        results.append(dict(test='shared minus independent',arm='note-aware' if informed else 'cache-only',
                            **contrast(pairs),changes=''))
    for inverted in (False,True):
        pairs=[]
        rng=Random(418)
        changes=0
        for c in generate(7195,10000):
            r=c.public
            proposal=allocate(r,risk)
            revision=update[r.group,int(c.signal)^inverted]
            changes+=proposal!=revision
            d={b:c.dispatch(proposal,r.first,revision,b)['loss'] for b in rng.sample([True,False],2)}
            pairs.append((d[False],d[True]))
        results.append(dict(test='permissive minus binding',arm='inverted' if inverted else 'calibrated',
                            **contrast(pairs),changes=changes))
    write('mechanisms.csv',results)


if __name__=='__main__': run()
