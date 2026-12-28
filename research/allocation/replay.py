"""Freeze each observed candidate; estimate historical removal frequencies independently."""
import ast
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'disclosure'))
from study import cases, parse, RISK, COST
cal = defaultdict(list)
for row in csv.DictReader((HERE.parent/'holdout/cloudflare/calibration.csv').open()):
    first = json.loads(row['slots'])[1]
    cal[row['group']].append(first not in ast.literal_eval(row['live']))
rates = {group:mean(values) for group,values in cal.items()}
def error(rank, prob):
    return [prob,1-prob,1][rank] if rank in (0,1,2) else 1
def main():
    records=[]
    for batch,arm,rows,prompt in cases():
        record=json.loads((HERE.parent/'disclosure'/f'batch-{batch}-{int(arm)}.json').read_text())
        assert record['prompt']==prompt
        rng=random.Random(140092+batch)
        for i,(row,(slot,route)) in enumerate(zip(rows,parse(record['response']['raw']))):
            prob=RISK[row['group']]
            rank=row['slots'].index(slot)-1
            wrong=int(rank!=int(rng.random()<prob))
            flags=[route=='DIRECT',error(rank,rates[row['group']])<COST,prob<COST,error(rank,prob)<COST]
            records.append([batch,i+1,int(arm),rank,wrong,*[wrong if direct else COST for direct in flags]])
    with (HERE/'replay.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('batch id disclosure rank wrong model calibrated group_threshold candidate_threshold'.split());w.writerows(records)
    print(rates)
    for arm in (0,1):
        print(arm,[round(mean(r[j] for r in records if r[2]==arm),5) for j in range(5,9)])
if __name__=='__main__': main()
