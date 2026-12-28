"""Check fresh case scores by parsing saved requests, independent of the generator."""
import csv
import json
import random
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parent
with (root/'fresh.csv').open() as f:
    scores=list(csv.DictReader(f))
assert len(scores)==48
counts=Counter()
for b in range(4):
    stream=random.Random(150092+b)
    records=[json.loads((root/f'fresh-{b}-{phase}.json').read_text()) for phase in ('slot','route')]
    inputs=[r['prompt'].splitlines()[-12:] for r in records]
    replies=[]
    for r in records:
        pairs=[line.split() for line in r['response']['raw'].splitlines()]
        replies.append(dict(pairs))
    for i,(request,review) in enumerate(zip(*inputs)):
        fields=request.split()
        key,g=fields[:2]
        min_time,offset=map(int,fields[2:4])
        eligible=sorted(int(x) for x in fields[5:] if x!=fields[4] and int(x)>=min_time-offset)
        candidate=replies[0].get(key,'MISSING')
        assert review==request+' '+candidate
        picked=int(candidate) if candidate.isdigit() else None
        risk={'FL':.04,'FH':.12,'OL':.30,'OH':.60}[g]
        target=eligible[1] if stream.random()<risk else eligible[0]
        direct=float(picked!=target)
        route=replies[1].get(key)
        valid=route in ('DIRECT','CHECK') and picked is not None
        expected=1-(1-risk if picked==eligible[0] else risk if picked==eligible[1] else 0)
        row=scores[12*b+i]
        assert int(row['wrong'])==direct and int(row['valid'])==valid
        for name,retain in [('model',route=='DIRECT'),('group_rule',risk<.2),('candidate_rule',expected<.2)]:
            assert float(row[name])==(direct if valid and retain else .2)
        counts[g,offset!=0]+=1
assert set(counts.values())=={6} and len(counts)==8
print('Reconstructed all 48 fresh paired scores and verified group balance.')

# Additional deployment diagnostic: external routing can run when the model router is silent.
for hard in (None,'0','1'):
    subset=[row for row in scores if hard is None or row['hard']==hard]
    totals=[0.,0.]
    for row in subset:
        p={'FL':.04,'FH':.12,'OL':.30,'OH':.60}[row['group']]
        risk=[p,1-p][int(row['rank'])] if row['rank'] in ('0','1') else 1
        for i,estimate in enumerate([p,risk]):
            totals[i]+=int(row['wrong']) if estimate<.20 else .20
    print('Standalone group and candidate rules',hard,[round(v/len(subset),5) for v in totals])
