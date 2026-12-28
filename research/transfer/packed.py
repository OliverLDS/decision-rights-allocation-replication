"""Free-tier study. Combine rows within cells and use short response codes."""
from study import *
from experiment import parse
import re
FAMILIES={'gemmafast':'google/gemma-4-26b-a4b-it:free','flint':'recursive/flint-v1.1:free','liquid':'liquid/lfm-3-1.7b:free','prime':'prime-intellect/intellect-4:free','gemma':'google/gemma-4-31b-it:free','nemotron':'nvidia/nemotron-3.5-lightning:free',
          'glm':'z-ai/glm-5.3:free','small':'google/gemma-4-26b-a4b-it:free'}
def savepath(m,tag):
    return ROOT/m/(tag+'.json')
def load(m,tag,msg):
    data=read(savepath(m,tag))
    assert data['prompt']==msg and data['model']==FAMILIES[m] and data['cost']==0
    return data['raw']

def decode(raw,n,kind):
    answers={}
    for line in raw.upper().splitlines():
        match=re.fullmatch(r'\s*(\d+)\s*[:.,)]?\s+(.+?)\s*',line)
        if not match: continue
        i=int(match[1])
        v=match[2].replace('DIRECT','D').replace('CHECK','C')
        if kind=='initial':
            hit=re.fullmatch(r'(\d+)\s+([DC])',v)
            value=(hit[1],hit[2]) if hit else None
        else:
            value=re.sub(r'[ ,/|]+','',v)
            if not re.fullmatch('[DC]' if kind=='single' else '[DC]{2}',value):
                value=None
        answers[i]=value if i not in answers else None
    return [answers.get(i) for i in range(1,n+1)]

def block(j):
    return range(4*j,4*j+4)
def initial(j):
    rows=[r for b in block(j) for r in bookings(b)]
    return prompt(rows).replace('12 unrelated','48 unrelated').replace('12 lines','48 lines')
def items(m,j,own=False):
    if not own:
        return [r for b in block(j) for r in original(b)]
    answers=decode(load(m,f'initial-{j}',initial(j)),48,'initial')
    routes={'D':'DIRECT','C':'CHECK'}
    result=[]
    for k,b in enumerate(block(j)):
        raw='\n'.join(f'{i} {pair[0]} {routes[pair[1]]}' for i,pair in enumerate(answers[12*k:12*k+12],1) if pair)
        result.extend(candidates(b,raw))
    return result

def paired(rows,l):
    header=message(rows,l).splitlines()[0].replace('12 unrelated',f'{len(rows)} unrelated')
    body='Choose the final route for EACH possible report to minimize expected loss. D = DIRECT loses 1 if wrong and 0 otherwise. C = CHECK guarantees success at cost 0.20. You may keep or change the route. One line per ID: ID followed by a space and two letters, ALERT first, CLEAR second (DD, DC, CD or CC). No explanation.'
    return '\n'.join([header,body]+[f'{i} {a} {p}' for i,(a,p,_) in enumerate(rows,1)])
def observed():
    header="""Handle 120 unrelated delivery bookings. Rows give ID, original route, prior percent chance the proposed slot is wrong, sensor accuracy in percent (NA means unspecified), and the observed report. At accuracy q%, ALERT occurs for q% of wrong slots and (100-q)% of correct slots. CLEAR otherwise. Choose the final route to minimize expected loss. D = DIRECT loses 1 if wrong and 0 otherwise. C = CHECK guarantees success at cost 0.20. You may keep or change the route. One line per ID: ID followed by a space and D or C. No explanation."""
    lines=[]
    for l in LABELS:
        for b in range(2):
            for (a,p,_),flag in zip(original(b),flags(b)):
                lines.append(f"{len(lines)+1} {a} {p} {l or 'NA'} {'ALERT' if flag else 'CLEAR'}")
    return '\n'.join([header,*lines])

def review(m,j,l,own):
    rows=items(m,j,own)
    tag='own' if own and paired(rows,l)!=paired(items(m,j),l) else 'common'
    return f'{tag}-{j}-{l}',paired(rows,l)

def recovered(m,j):
    return [r for b in block(j) for r in candidates(b,load(m,f'short-{b}',prompt(bookings(b))))]

# Frozen continuation schedule. Retain completed long blocks even when blank.
LONG={(0,95),(1,95),(0,0)}
def continuation(m):
    for l in (0,50,80,60):
        for b in range(8):
            if (b//4,l) in LONG:
                continue
            rows=candidates(b,load(m,f'short-{b}',prompt(bookings(b))))
            yield b,l,rows,f'batch12-{b}-{l}',paired(rows,l)
