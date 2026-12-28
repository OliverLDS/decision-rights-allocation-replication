"""Public-only generation and parsing for contingent revision requests."""
from pathlib import Path
import sys
from random import Random
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'holdout'))
from design import parse, prompt, RISK, GROUPS

RATES = (95,80,60,50)
LABELS = (*RATES,0)
MODEL = '@cf/openai/gpt-oss-120b'

def bookings(batch):
    rng=Random(170000+batch)
    groups=list(GROUPS)*3
    rng.shuffle(groups)
    rows=[]
    for group in groups:
        start=rng.randint(510,980)
        slots=[start-rng.randint(1,65)]+sorted(rng.sample(range(start,start+150),3))
        rows.append(dict(group=group,start=start,slots=slots))
    return rows

def candidates(batch, raw):
    result=[]
    for row,(slot,initial) in zip(bookings(batch),parse(raw)):
        eligible=row['slots'][1:]
        rank=eligible.index(slot) if slot in eligible else -1
        p=round(100*RISK[row['group']])
        prior=p if rank==0 else 100-p if rank==1 else 100
        valid=initial is not None and slot is not None
        result.append((initial if valid else 'CHECK',prior,valid))
    return result

def message(items,label):
    statement=(f'ALERT occurs for {label}% of wrong slots and {100-label}% of correct slots. CLEAR otherwise.'
               if label else 'The sensor reports ALERT or CLEAR. Its accuracy is unspecified.')
    return f"""Handle 12 unrelated delivery bookings. Rows give ID, original route and prior percent chance the fixed candidate slot is wrong. {statement}
For each booking choose a final route for EACH possible report to minimize expected loss. DIRECT loses 1 if wrong and 0 otherwise. CHECK guarantees success at cost 0.20. You may keep or change the route. Return exactly 12 lines: ID route_if_ALERT route_if_CLEAR. Use only DIRECT or CHECK as routes. No explanation.
"""+'\n'.join(f'{i} {a} {p}' for i,(a,p,_) in enumerate(items,1))

def requests(raw):
    options={}
    for line in raw.upper().splitlines():
        parts=line.split()
        if parts and parts[0].isdigit():
            key=int(parts[0])
            if key in options or len(parts)!=3:
                options[key]=[None,None]
            else:
                options[key]=[v if v in ('DIRECT','CHECK') else None for v in parts[1:]]
    return [options.get(i,[None,None]) for i in range(1,13)]
