"""Rebuild measurement checks and exploratory replays without an inference client."""
from instrument import ROOT, fresh, local, score
from evaluate import model
from robustness import ranges
import json

local()
rows=fresh(33)
calls=[json.loads(s) for s in (ROOT/'free3.jsonl').read_text().splitlines()]
answers=[]
for i,call in enumerate(calls[:8]):
    assert call['returned']==call['model']=='nvidia/nemotron-3.5-super-vl:free'
    assert call['cost']==0
    assert call['prompt'].splitlines()[1:]==[
        f"{j}. {x['prompt']}" for j,x in enumerate(rows[i*4:i*4+4],1)]
    batch=json.loads(call['raw'])
    assert isinstance(batch,list) and len(batch)==4
    answers.extend(batch)
assert score(rows,answers,'free3')==['name']
for prefix in ('initial_','recovered_'):
    model(3,prefix)
    ranges(3,prefix)
