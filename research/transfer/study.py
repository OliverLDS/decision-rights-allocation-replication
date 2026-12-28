"""Construct paired review prompts and read immutable records."""
from pathlib import Path
import json
import sys
import csv
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'permissions'
sys.path.insert(0,str(BASE))
from experiment import MODEL, LABELS, RATES, candidates, bookings, message, prompt, requests
MODELS={'llama':'@cf/meta/llama-3.3-70b-instruct-fp8-fast',
        'mistral':'@cf/mistralai/mistral-small-3.1-24b-instruct','gpt':MODEL}

def read(path):
    return json.loads(path.read_text())

def original(b):
    return candidates(b,read(BASE/f'initial-{b}.json')['response']['raw'])

def flags(b):
    with (BASE/'cases.csv').open() as stream:
        return [int(r['alert']) for r in csv.DictReader(stream)
                if r['batch']==str(b) and r['actual']=='80' and r['arm']=='correct']

def single(b,label):
    header=message(original(b),label).splitlines()[0]
    header=header.replace('slot is wrong.', 'slot is wrong, followed by the sensor report.')
    question='Choose a final route for the observed report to minimize expected loss. DIRECT loses 1 if wrong and 0 otherwise. CHECK guarantees success at cost 0.20. You may keep or change the route. Return exactly 12 lines: ID ROUTE. Use only DIRECT or CHECK as routes. No explanation.'
    rows=[f"{i} {a} {p} {'ALERT' if signal else 'CLEAR'}" for i,((a,p,_),signal) in enumerate(zip(original(b),flags(b)),1)]
    assert len(rows)==12
    return '\n'.join([header,question,*rows])

def observe(raw):
    found={}
    for line in raw.upper().splitlines():
        parts=line.split()
        if parts and parts[0].isdigit():
            i=int(parts[0])
            found[i]=parts[1] if i not in found and len(parts)==2 and parts[1] in ('DIRECT','CHECK') else None
    return [found.get(i) for i in range(1,13)]

def path_for(model,tag):
    return (BASE if model=='gpt' and not tag.startswith('single') else ROOT/model)/(tag+'.json')

def answer(model,tag,text):
    data=read(path_for(model,tag))
    assert data['prompt']==text
    if 'model' in data:
        assert data['model']==MODELS[model]
    return data['response']['raw']
