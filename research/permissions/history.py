"""Fixed-request replays. Savings are binding loss minus permitted loss."""
import csv
from random import Random
from statistics import mean, stdev
from pathlib import Path
ROOT=Path(__file__).resolve().parent
POLICIES=('binding','escalate','release','full')

def permitted(initial,requested,policy):
    direction='escalate' if initial=='DIRECT' else 'release'
    return requested if requested and policy in ('full',direction) else initial

def write(name,rows):
    with (ROOT/name).open('w') as out:
        writer=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def interval(values):
    rng=Random(170199)
    sims=sorted(sum(rng.choices(values,k=len(values)))/len(values) for _ in range(10000))
    return sims[249],sims[9749]

def run():
    with (ROOT.parent/'revision/paired.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==96 and all(r['valid']=='1' for r in rows)
    table=[]
    prices=[]
    missing=[]
    for policy in POLICIES:
        for cents in range(101):
            price=cents/100
            differences=[]
            changes=0
            totals=[]
            for r in rows:
                a=r['initial']
                final=permitted(a,r['final'],policy)
                changes+=int(a!=final)
                direct=int(r['wrong'])
                totals.append(direct if final=='DIRECT' else price)
                differences.append((direct if a=='DIRECT' else price)-totals[-1])
            prices.append(dict(policy=policy,cents=cents,changes=changes,loss=mean(totals),
                               net_cost_ceiling=mean(differences)))
            if cents!=20:
                continue
            batches=[mean(v for v,r in zip(differences,rows) if int(r['batch'])==b) for b in range(8)]
            lo,hi=interval(batches)
            omit=[mean(batches[:b]+batches[b+1:]) for b in range(8)]
            table.append(dict(policy=policy,changes=changes,loss=mean(totals),savings=mean(differences),
                              low=lo,high=hi,omit_min=min(omit),omit_max=max(omit)))
            print(policy,'loss gain interval LOO SD',*[round(x,6) for x in
                  [mean(totals),mean(differences),lo,hi,min(omit),max(omit),stdev(batches)]])
            for unit,values in [('row',differences),('batch',batches)]:
                for m in range(len(values)+1):
                    missing.append(dict(policy=policy,unit=unit,missing=m,
                         expected_gain=mean(values)*(1-m/len(values)),
                         minimum_gain=sum(sorted(values)[:len(values)-m])/len(values),
                         maximum_gain=sum(sorted(values)[m:])/len(values)))
    write('historical.csv',table)
    write('prices.csv',prices)
    write('missing.csv',missing)
if __name__=='__main__':
    run()
