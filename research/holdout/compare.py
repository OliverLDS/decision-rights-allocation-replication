"""Paired service comparison. Shared booking states, different inference stacks."""
from design import ROOT
from score import write
import csv,random
from statistics import mean


def read(path):
    with path.open() as file: return list(csv.DictReader(file))


def compare():
    primary=read(ROOT/'test.csv')
    other=read(ROOT/'cloudflare'/'test.csv')
    assert len(primary)==len(other)==192
    paired=[]
    for a,b in zip(primary,other):
        assert all(a[k]==b[k] for k in ('id','batch','group','start','slots','live'))
        paired.append(dict(batch=int(a['batch']),id=int(a['id']),
            valid_both=int(a['invalid']==b['invalid']=='0'),
            gap=float(a['joint'])-float(b['joint']),
            same_route=int(a['choice']==b['choice']),same_slot=int(a['slot']==b['slot'])))
    write('paired.csv',paired)
    overlap=[r for r in paired if r['valid_both']]
    print('overlap',len(overlap),'same route',sum(r['same_route'] for r in overlap),
          'same slot',sum(r['same_slot'] for r in overlap))
    d=[mean(r['gap'] for r in paired if r['batch']==i) for i in range(5,21)]
    rng=random.Random(130094)
    boot=sorted(sum(rng.choices(d,k=16))/16 for _ in range(10000))
    print('Nemotron - Cloudflare joint',mean(d),boot[249],boot[9749])


    # Post hoc influence diagnostic. Each omission removes one shared call.
    cases=read(ROOT/'cloudflare'/'test.csv')
    for i in range(5,21):
        others=[r for r in cases if int(r['batch'])!=i]
        if all(r['joint_retain']==r['risk_retain'] for r in others):
            print('All risk-rule deviations in batch',i,'losses excluding this call',
                  {k:mean(float(r[k]) for r in others) for k in ['joint','check','learned','risk']})

if __name__=='__main__': compare()
