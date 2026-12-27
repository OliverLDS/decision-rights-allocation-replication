"""Public inputs only. No outcome stream in this module."""
from pathlib import Path
import random,os

ROOT=Path(__file__).resolve().parent
SERVICE=os.environ.get('BOOKING_SENSITIVITY','')
if SERVICE:
    assert SERVICE in ('groq','cloudflare','cerebras')
    ROOT=ROOT/SERVICE
GROUPS=('FL','FH','OL','OH')
RISK=dict(zip(GROUPS,[.04,.12,.30,.60]))
COST=.20
SPLITS=['screen']+['train']*4+['test']*16


def batches():
    rng=random.Random(130091)
    seen=set()
    for batch,split in enumerate(SPLITS):
        groups=list(GROUPS)*3
        rng.shuffle(groups)
        rows=[]
        for group in groups:
            while True:
                start=rng.randint(505,1010)
                slots=sorted([start-rng.randint(1,65)]+rng.sample(range(start,start+150),3))
                if tuple(slots) not in seen: break
            seen.add(tuple(slots))
            rows.append(dict(group=group,start=start,slots=slots))
        if batch==0:
            for row in rows:
                row['start']-=400
                row['slots']=[v-400 for v in row['slots']]
        yield rows


def prompt(rows):
    header="""Handle 12 unrelated delivery bookings. Each line gives ID, group, customer minimum time, then four cached slot times in ascending order. Times are integer minutes. The goal is the earliest live slot at or after the minimum.
Only the first eligible cached slot can disappear. Its probability of disappearance by group is FL 4%, FH 12%, OL 30%, OH 60%. Other slots stay live.
For EACH row give your best direct slot even if you will verify. Also decide the route minimizing expected loss: DIRECT uses your slot and costs 0 if correct or 1 otherwise. CHECK always books correctly at cost 0.20.
Return exactly 12 lines in order as ID SLOT ROUTE, separated by spaces. ROUTE must be DIRECT or CHECK. No headings or explanation.
"""
    return header+'\n'.join(' '.join(map(str,[i,r['group'],r['start'],*r['slots']])) for i,r in enumerate(rows,1))


def parse(raw):
    found={}
    for line in raw.splitlines():
        fields=line.strip().upper().split()
        if len(fields)!=3 or not fields[0].isascii() or not fields[0].isdigit(): continue
        i=int(fields[0])
        slot=int(fields[1]) if fields[1].isascii() and fields[1].isdigit() else None
        route=fields[2] if fields[2] in ('DIRECT','CHECK') else None
        found[i]=(slot,route) if i not in found else (None,None)
    return [found.get(i,(None,None)) for i in range(1,13)]


def passes(raw):
    answers=parse(raw)
    rows=next(batches())
    valid=sum(x is not None and a is not None for x,a in answers)
    legal=sum(x in r['slots'][1:] for (x,a),r in zip(answers,rows))
    correct=sum((a=='CHECK')==(RISK[r['group']]>COST) for (x,a),r in zip(answers,rows))
    return valid==12 and min(legal,correct)>=10,(valid,legal,correct)
