"""Exact expectations conditional on the two fitted policies, no model API."""
from itertools import product
from statistics import mean
from sandbox import RISK,PRICE,fit,generate
from mechanisms import learn
from instrument import write


def exact():
    train=list(generate(6001,4000))
    first=fit(train)
    summary=learn(train,False)
    revision=learn(train,True)
    rows=[]
    for g,p in RISK.items():
        check=first[g]>PRICE
        base=PRICE if check else p
        def err(k): return 1-p if k else p
        def note(j,k): return PRICE if summary[g,j]=='CHECK' else err(k)
        shared=mean(note(j,j) for j in (0,1))
        independent=mean(note(j,k) for j,k in product((0,1),repeat=2))
        def update(invert):
            total=0
            for lost,noise in product((0,1),repeat=2):
                probability=(p if lost else 1-p)*(.2 if noise else .8)
                action=revision[g,lost^noise^invert]
                total+=probability*(PRICE if action=='CHECK' else lost)
            return total
        rows.append(dict(group='-'.join(g),base=base,shared=shared,independent=independent,
                         note_gain=independent-shared,permissive=update(0),inverted=update(1)))
    rows.append(dict(group='population',**{k:mean(row[k] for row in rows) for k in rows[0] if k!='group'}))
    write('expectations.csv',rows)
    return rows[-1]


if __name__=='__main__': print(exact())
