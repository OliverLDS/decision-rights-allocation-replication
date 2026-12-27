"""Supplementary exposure, invalid-response and calibration checks. No inference calls."""
import csv,itertools
from statistics import mean
from design import ROOT,RISK,COST,GROUPS
from score import write


def read(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def run():
    train=read('calibration.csv')
    test=read('test.csv')
    totals=[]
    for row in test:
        p=RISK[row['group']]
        times=[int(t) for t in row['slots'].strip('[]').split(',') if int(t)>=int(row['start'])]
        slot=int(row['slot']) if row['slot'] else None
        row['expected']=p if slot==times[0] else (1-p if slot==times[1] else 1.)
    for arm in ['direct','check','joint','learned','risk']:
        def retain(r):
            return arm=='direct' or (arm!='check' and int(r[arm+'_retain'])==1)
        live=[float(r[arm]) for r in test]
        totals.append(dict(policy=arm,observed=mean(live),
            expected=mean(r['expected'] if retain(r) else COST for r in test),
            retained=sum(retain(r) for r in test)))
    write('policies.csv',totals)
    # Vary every missing slot across correct/incorrect. A missing route may be either.
    # Training choices affect the external threshold in all test records of a group.
    bounds=[]
    for g in GROUPS:
        cal=[r for r in train if r['group']==g]
        rows=[r for r in test if r['group']==g]
        low=sum(int(r['direct']) for r in cal if r['slot'])
        high=low+sum(not r['slot'] for r in cal)
        arms={count/len(cal)<=COST for count in (low,high)}
        def gaps(r,ext):
            actions=[r['choice']=='DIRECT'] if r['choice'] else [False,True]
            errors=[int(r['direct'])] if r['slot'] else [0,1]
            return [(int(own)-int(ext))*(e-COST) for own,e in itertools.product(actions,errors)]
        lo=min(mean(min(gaps(r,ext)) for r in rows) for ext in arms)
        hi=max(mean(max(gaps(r,ext)) for r in rows) for ext in arms)
        bounds.append(dict(group=g,train_n=len(cal),errors=sum(int(r['direct']) for r in cal),
            test_invalid=sum(int(r['invalid']) for r in rows),train_invalid=sum(int(r['invalid']) for r in cal),
            gap_min=lo,gap_max=hi))
    write('sensitivity.csv',bounds)
    print(totals)
    print('Gap under arbitrary binary completions',mean(x['gap_min'] for x in bounds),
          mean(x['gap_max'] for x in bounds))


if __name__=='__main__': run()


def available_training():
    train=read('calibration.csv')
    test=read('test.csv')
    rates={}
    results=[]
    for g in GROUPS:
        tr=[r for r in train if r['group']==g]
        observed=[int(r['direct']) for r in tr if r['slot']]
        rates[g]=mean(observed) if observed else 1
        results.append(dict(group=g,n=len(tr),answered=len(observed),
            primary=mean(int(r['direct']) for r in tr),available=rates[g] if observed else None,
            action='CHECK' if rates[g]>COST else 'DIRECT'))
    write('observed_training.csv',results)
    print('Observed calibration only, full test loss',mean(
        COST if rates[r['group']]>COST else float(r['direct']) for r in test))


if __name__=='__main__': available_training()
