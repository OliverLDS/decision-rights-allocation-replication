"""Independently reconstruct primary losses from transcripts and integer event weights."""
import csv
import json
import math
from collections import defaultdict
from random import Random
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parent

def read(tag):
    return json.loads((ROOT/(tag+'.json')).read_text())

def lines(record):
    keyed=defaultdict(list)
    for line in record['response']['raw'].upper().splitlines():
        parts=line.split()
        if parts and parts[0].isdigit():
            keyed[int(parts[0])].append(parts[1:])
    return {i:v[0] for i,v in keyed.items() if len(v)==1 and len(v[0])==2}

def check():
    sums=defaultdict(list)
    paired={}
    for b in range(8):
        initial=read(f'initial-{b}')
        answers=lines(initial)
        draws=Random(172000+b)
        sensor=Random(173000+b)
        review={x:read(f'review-{b}-{x}') for x in (0,50,60,80,95)}
        rules={x:lines(r) for x,r in review.items()}
        for label,r in review.items():
            if label:
                assert f'ALERT occurs for {label}% of wrong slots and {100-label}% of correct slots' in r['prompt']
            else:
                assert 'accuracy is unspecified' in r['prompt']
        for line in initial['prompt'].splitlines()[-12:]:
            key,group,minimum,*times=line.split()
            i=int(key)
            rate={'FL':4,'FH':12,'OL':30,'OH':60}[group]
            eligible=sorted(int(t) for t in times if int(t)>=int(minimum))
            slot,action=answers.get(i,('',''))
            valid=slot.isdigit() and action in ('DIRECT','CHECK')
            candidate=int(slot) if slot.isdigit() else None
            if not valid:
                action='CHECK'
            prob={eligible[0]:100-rate,eligible[1]:rate}.get(candidate,0)
            for r in review.values():
                assert r['prompt'].splitlines()[i-13]==f'{i} {action} {100-prob}'
            wrong=int(candidate!=eligible[int(draws.random()*100<rate)])
            uniform=sensor.random()
            for q in (50,60,80,95):
                flag=uniform*100<(q if wrong else 100-q)
                for arm,label in [('correct',q),('omitted',0),('stated95',95)]:
                    choices=rules[label].get(i,('',''))
                    loss=defaultdict(float)
                    for alert in (False,True):
                        request=choices[0 if alert else 1]
                        chosen=request if valid and request in ('CHECK','DIRECT') else action
                        # Weights out of 10,000 for correct and wrong with this report.
                        w_correct=prob*(100-q if alert else q)
                        w_wrong=(100-prob)*(q if alert else 100-q)
                        check=(w_correct+w_wrong)/5
                        optimal=('CHECK' if check<w_wrong else 'DIRECT') if check!=w_wrong else action
                        routes=dict(binding=action,full=chosen,
                                    escalate='CHECK' if 'CHECK' in (action,chosen) else 'DIRECT',
                                    release='DIRECT' if 'DIRECT' in (action,chosen) else 'CHECK',
                                    bayes=optimal if valid else action)
                        for k,a in routes.items():
                            loss[k]+=(check if a=='CHECK' else w_wrong)/10000
                            if alert==flag:
                                loss['draw_'+k]=.2 if a=='CHECK' else wrong
                    paired[b,i,q,arm]=loss
                    for k,v in loss.items():
                        sums[q,arm,k].append(v)
    with (ROOT/'cases.csv').open() as f:
        for row in csv.DictReader(f):
            item=paired.pop((int(row['batch']),int(row['id']),int(row['actual']),row['arm']))
            for key,value in item.items():
                assert abs(float(row[key])-value)<1e-12
    assert not paired
    with (ROOT/'summary.csv').open() as f:
        results=list(csv.DictReader(f))
    assert len(results)==60
    for row in results:
        q,arm,k=int(row['actual']),row['arm'],row['policy']
        for field,key in [('expected',k),('realized','draw_'+k)]:
            assert math.isclose(mean(sums[q,arm,key]),float(row[field]),abs_tol=1e-12)
    print('Checked all 1,152 paired scenarios and 60 policy summaries against raw calls.')

if __name__=='__main__':
    check()
