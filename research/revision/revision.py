"""Pair enforcement policies on the same proposed revisions."""
import argparse
import csv
import json
import random
import subprocess
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'disclosure'))
from study import cases, parse, RISK, COST

HEADER = """Handle 12 unrelated delivery bookings. Each row lists ID, original route, prior percent chance the proposed slot is wrong, and a new noisy sensor report. ALERT occurs for 80% of wrong slots and 20% of correct slots. CLEAR otherwise. Choose the final route minimizing expected loss after this report. DIRECT uses the fixed proposal and loses 1 if wrong, 0 otherwise. CHECK always costs 0.20 and succeeds. You may keep or change the original route. Return 12 lines of ID DIRECT or ID CHECK only.
"""

def inputs():
    sensor = random.Random(160091)
    for batch, disclosed, rows, prompt in cases():
        if not disclosed:
            continue
        saved = json.loads((ROOT.parent/'disclosure'/f'batch-{batch}-1.json').read_text())
        assert saved['prompt'] == prompt
        live = random.Random(140092 + batch)
        items = []
        for i, (row, (slot, initial)) in enumerate(zip(rows,parse(saved['response']['raw'])),1):
            rank = row['slots'].index(slot) - 1
            assert rank in (0,1) and initial in ('DIRECT','CHECK')
            p = RISK[row['group']]
            wrong = int(rank != int(live.random() < p))
            prior = round(100 * (p if rank == 0 else 1-p))
            alert = sensor.random() < (.8 if wrong else .2)
            items.append((i,initial,prior,'ALERT' if alert else 'CLEAR',wrong))
        yield batch, items

def review(batch, items, collect):
    msg = HEADER + '\n'.join(' '.join(map(str,row[:4])) for row in items)
    path = ROOT/f'review-{batch}.json'
    if not path.exists():
        if not collect:
            raise SystemExit('Missing ' + path.name)
        proc = subprocess.run(['Rscript','--vanilla',str(ROOT.parent/'holdout/provider.R'),'cloudflare'],
                              input=msg,text=True,capture_output=True,check=True)
        reply = json.loads(proc.stdout)
        if 'error' in reply:
            raise SystemExit(reply['error'])
        path.write_text(json.dumps(dict(prompt=msg,response=reply)))
    saved = json.loads(path.read_text())
    assert saved['prompt'] == msg
    answers = {}
    for line in saved['response']['raw'].upper().splitlines():
        parts = line.split()
        if len(parts)==2 and parts[0].isdigit():
            key = int(parts[0])
            answers[key] = parts[1] if key not in answers else ''
    return answers

def run(collect):
    records = []
    for batch, items in inputs():
        replies = review(batch,items,collect)
        for i,initial,prior,flag,wrong in items:
            request = replies.get(i,'')
            valid = request in ('DIRECT','CHECK')
            final = request if valid else initial
            a,b = (4,1) if flag=='ALERT' else (1,4)
            posterior = a*prior/(a*prior+b*(100-prior))
            rule = 'CHECK' if posterior > COST else 'DIRECT'
            def loss(route):
                return wrong if route=='DIRECT' else COST
            records.append(dict(batch=batch,id=i,initial=initial,prior=prior,flag=flag,wrong=wrong,
                                valid=int(valid),final=final,rule=rule,binding=loss(initial),
                                revisable=loss(final),benchmark=loss(rule),gap=loss(final)-loss(initial)))
    with (ROOT/'paired.csv').open('w') as f:
        writer = csv.DictWriter(f,fieldnames=records[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    for name in ['valid','binding','revisable','benchmark','gap']:
        print(name,mean(r[name] for r in records))
    print('helped',sum(r['gap']<0 for r in records),'hurt',sum(r['gap']>0 for r in records))
    print('batch gaps',[mean(r['gap'] for r in records if r['batch']==b) for b in range(8)])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    run(parser.parse_args().collect)
