"""Reconstruct the four exposure cells from independent role probes."""
import csv
import json
from itertools import product
from statistics import mean
from collect import ROOT, LOG, cases, requests

raw = list(map(json.loads, LOG.read_text().splitlines()))
expected = list(requests())
assert len(raw) == len(expected) == 128
responses = {}
for prompt, row in zip(expected, raw):
    assert prompt.items() <= row.items() and row['answer'] in ('A', 'B')
    key = tuple(row[k] for k in ('case','role','variant','reverse'))
    assert key not in responses
    responses[key] = int((row['answer']=='A') != bool(row['reverse']))
bits = (0, 1)
records = []
for c in cases():
    i = c['case']
    truth = int(c['stock'] - c['reserved'] >= c['requested'])
    assert truth == int(c['margin'] > 0)
    for order in ('balanced','normal','reversed'):
        labels = bits if order=='balanced' else [int(order=='reversed')]
        r = [mean(responses[i,'allocate',j,b] for b in labels) for j in bits]
        e = [mean(responses[i,'execute',k,b] != truth for b in labels) for k in bits]
        loss = {}
        for j,k in product(bits,repeat=2):
            # Replay actual constrained decisions, averaging over independent option orders.
            loss[j,k] = mean(float(responses[i,'execute',k,b] != truth)
                             if responses[i,'allocate',j,a] else 0.2
                             for a,b in product(labels,repeat=2))
        match = (loss[0,0]+loss[1,1])/2
        opposite = (loss[0,1]+loss[1,0])/2
        gap = match-opposite
        assert abs(gap-(r[1]-r[0])*(e[1]-e[0])/2) < 1e-12
        records.append(dict(**c,order=order,retain0=r[0],retain1=r[1],error0=e[0],error1=e[1],
                            **{f'loss{j}{k}':v for (j,k),v in loss.items()},
                            match=match,opposite=opposite,independent=(match+opposite)/2,gap=round(gap,10)))


def write(name, rows):
    with (ROOT/name).open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


write('cases.csv',records)
summary=[]
for order in ('balanced','normal','reversed'):
    group=[d for d in records if d['order']==order]
    means={k:round(mean(d[k] for d in group),8) for k in list(group[0])[6:]}
    counts=dict(retention_changes=sum(d['retain0']!=d['retain1'] for d in group),
                error_changes=sum(d['error0']!=d['error1'] for d in group),
                positive=sum(d['gap']>0 for d in group),negative=sum(d['gap']<0 for d in group))
    summary.append(dict(order=order,**means,**counts))
write('summary.csv',summary)
for role in ('allocate','execute'):
    print(role,'order flips out of 32:',sum(responses[i,role,v,0]!=responses[i,role,v,1]
                                               for i in range(16) for v in bits))
print('Prompt evaluation seconds:',round(sum(d['ms'] for d in raw)/1000,2))

control_log=ROOT / 'controls.jsonl'
if control_log.exists():
    from controls import controls
    checks=list(map(json.loads,control_log.read_text().splitlines()))
    assert len(checks)==16
    for q,row in zip(controls(),checks):
        assert q.items() <= row.items() and row['answer'] in ('A','B')
    for start,end in [(0,4),(4,6),(6,8)]:
        print('Controls',start,end-1,sum(d['expected']==d['answer'] for d in checks
                                         if start<=d['case']<end),'of',2*(end-start))
