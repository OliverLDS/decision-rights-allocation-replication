"""Read-only scoring of the 64 original prompts. Generate independent transfer checks."""
import csv,json,re,random
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parent
DEV=ROOT.parent/'development'


def write(name, rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def score(rows, answers, prefix):
    assert len(rows)==len(answers) and len(rows) in (32,64)
    output=[]
    groups=defaultdict(list)
    for row,ans in zip(rows,answers):
        opts=re.search(r'A: ([A-Z]+)\. B: ([A-Z]+)\.',row['prompt']).groups()
        response=ans.strip().upper()
        letter=row['format']=='letter'
        labels=('A','B') if letter else opts
        valid=response in labels
        action=opts[labels.index(response)] if valid else 'INVALID'
        data=dict(**row,raw=ans,action=action,valid=int(valid),correct=int(response==row['expected']))
        output.append(data)
        groups[row['format'],row['role']].append(data)
    summary=[]
    for (fmt,role),group in sorted(groups.items()):
        pairs=defaultdict(list)
        for x in group: pairs[x['item']].append(x['action'])
        assert len(pairs)==8 and all(len(a)==2 for a in pairs.values())
        flips=sum(a!=b and 'INVALID' not in (a,b) for a,b in pairs.values())
        valid=sum(x['valid'] for x in group)
        correct=sum(x['correct'] for x in group)
        summary.append(dict(format=fmt,role=role,valid=valid,correct=correct,flips=flips,
                            passed=valid==16 and correct>=14 and flips<=1))
    write(prefix+'_scores.csv',output)
    write(prefix+'_summary.csv',summary)
    print(prefix,summary,flush=True)
    return [fmt for fmt in ('name','letter') if sum(x['format']==fmt and x['passed'] for x in summary)==2]


def local():
    rows=list(csv.DictReader((DEV/'format_checks.csv').open()))
    log=[json.loads(line) for line in (DEV/'gemma.jsonl').read_text().splitlines()]
    assert [r['prompt'] for r in rows]==[a['prompt'] for a in log]
    return score(rows,[x['raw'] for x in log],'local')


def fresh(seed=0):
    rows=[]
    for stock,reserved,requested in [(37,8,28),(37,8,30),(65,7,58),(65,7,63)]:
        stock+=seed
        requested+=seed
        for stale in (0,1):
            n=stock-reserved
            cache=(requested-1 if n>=requested else requested+1) if stale else n
            record=f'Ledger: {stock} units, {reserved} reserved. Request: {requested}. Cached available: {cache}. '
            for role,rule,labels,target in [
                ('action','Approve if units minus reserved is at least the request, otherwise decline. Ignore the cache.',
                 ['APPROVE','DECLINE'],int(n<requested)),
                ('assignment','Use CHECK if the cache differs from units minus reserved, otherwise DIRECT.',
                 ['DIRECT','CHECK'],int(cache!=n))]:
                for rev in (0,1):
                    a,b=labels[rev],labels[1-rev]
                    prompt=record+rule+f' A: {a}. B: {b}. Reply with the action name, {a} or {b}.'
                    rows.append(dict(item=f'{stock}-{requested}-{stale}-{role}',role=role,format='name',
                                     reverse=rev,prompt=prompt,expected=labels[target]))
    # Keep reversed versions apart in provider batches.
    rng=random.Random(1700+seed)
    blocks=[rows[::2],rows[1::2]]
    for block in blocks: rng.shuffle(block)
    return blocks[0]+blocks[1]


if __name__=='__main__': local()
