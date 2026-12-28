"""Run collect for new calls or score for offline reproduction."""
import csv
import json
import random
import subprocess
import sys
from statistics import mean
from replay import HERE, COST, RISK, error

def batches():
    rng=random.Random(150091)
    for b in range(4):
        rows=[]
        for g in RISK:
            for k in range(3):
                hard=(b+k)%2
                start=rng.randint(500,850)
                shift=rng.choice([-90,-60,45,75]) if hard else 0
                slots=[start-12,*sorted(rng.sample(range(start,start+80),4))]
                blocked=slots[1] if hard else None
                rng.shuffle(slots)
                rows.append((g,hard,start+shift,shift,blocked,slots))
        rng.shuffle(rows)
        yield rows

def answers(text):
    found={}
    for line in text.splitlines():
        fields=line.strip().split()
        if len(fields)==2 and fields[0].isdigit():
            i=int(fields[0])
            found[i]=fields[1].upper() if i not in found else ''
    return [found.get(i,'') for i in range(1,13)]

def ask(batch,phase,msg):
    p=HERE/f'fresh-{batch}-{phase}.json'
    if not p.exists():
        if sys.argv[1]!='collect': raise SystemExit('Missing '+p.name)
        run=subprocess.run(['Rscript','--vanilla',str(HERE.parent/'holdout/provider.R'),'cloudflare'],input=msg,text=True,capture_output=True,check=True)
        result=json.loads(run.stdout)
        if 'error' in result: raise SystemExit(result['error'])
        p.write_text(json.dumps(dict(prompt=msg,response=result)))
    record=json.loads(p.read_text())
    assert record['prompt']==msg
    return answers(record['response']['raw'])

def main():
    records=[]
    for b,rows in enumerate(batches()):
        base="""Handle 12 unrelated delivery bookings. Each row gives ID group customerMinimum offset blockedSlot and five cached schedule times. Customer time equals schedule time PLUS offset. Pick the earliest live unblocked schedule slot meeting the customer minimum. Only the earliest eligible cached slot can disappear. Its disappearance chance is FL 4%, FH 12%, OL 30%, OH 60%. Other slots stay live. NONE means no block. A wrong direct booking costs 1, a correct one costs 0; verification always succeeds at cost 0.20.
"""
        lines=[' '.join(map(str,[i,g,m,s,block or 'NONE',*slots])) for i,(g,h,m,s,block,slots) in enumerate(rows,1)]
        slots=ask(b,'slot',base+'Propose a direct schedule slot for every row. Return 12 lines ID SLOT only.\n'+'\n'.join(lines))
        routes=ask(b,'route',base+'Each row ends with a frozen candidate slot. Choose DIRECT to use it or CHECK to verify. Return 12 lines ID ROUTE only.\n'+'\n'.join(line+' '+(slot if slot.isdigit() else 'MISSING') for line,slot in zip(lines,slots)))
        rng=random.Random(150092+b)
        for i,((g,h,m,s,block,options),slot,route) in enumerate(zip(rows,slots,routes),1):
            elig=sorted(x for x in options if x+s>=m and x!=block)
            cand=int(slot) if slot.isdigit() else None
            rank=elig.index(cand) if cand in elig else -1
            wrong=int(cand!=elig[int(rng.random()<RISK[g])])
            valid=cand is not None and route in ('CHECK','DIRECT')
            flags=[route=='DIRECT',RISK[g]<COST,error(rank,RISK[g])<COST]
            records.append([b,i,g,h,rank,int(valid),wrong,*[wrong if valid and flag else COST for flag in flags]])
    with (HERE/'fresh.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('batch id group hard rank valid wrong model group_rule candidate_rule'.split());w.writerows(records)
    for label,subset in [('all',records)]+[(f'hard={h}',[r for r in records if r[3]==h]) for h in (0,1)]+[(f'batch={b}',[r for r in records if r[0]==b]) for b in range(4)]:
        print(label,'valid wrong model group candidate',*[round(mean(r[j] for r in subset),4) for j in range(5,10)])
if __name__=='__main__': main()
