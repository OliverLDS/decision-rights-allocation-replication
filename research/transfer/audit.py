"""Check the grid against event enumeration and the replay against Stage 3."""
from economics import *
def table(path):
    return list(csv.DictReader(path.read_text().splitlines()))
def check(r):
    c,d,h=[float(r[k]) for k in ('price','error','overhead')]
    weights=MIX[r['mix']]
    costs=[0,h,h,h]
    for row in rows:
        w=weights[groups.index(row['group'])]/(24*sum(weights))
        p=int(row['prior'])/100
        initial=row['initial']=='CHECK'
        for wrong,prob,al in [(1,p,int(r['sensitivity'])/100),(0,1-p,1-int(r['specificity'])/100)]:
            for alert,z in [(True,al),(False,1-al)]:
                for i,verify in enumerate([initial,initial or alert,initial and alert,alert]):
                    costs[i]+=w*prob*z*(c if verify else wrong*d)
    names=['binding','escalation','release','full']
    assert all(abs(costs[0]-v-float(r[k]))<1e-9 for k,v in zip(names,costs))
    assert r['optima']=='+'.join(k for k,v in zip(names,costs) if v-min(costs)<1e-10)

with (ROOT/'economics.csv').open() as f:
    seen=set()
    for i,r in enumerate(csv.DictReader(f)):
        key=tuple(r[k] for k in list(r)[:6])
        assert key not in seen
        seen.add(key)
        if i%431==0 or i==65339: check(r)
    assert len(seen)==65340
for r in table(BASE/'boundaries.csv'):
    q=float(r['threshold'])
    assert abs(savings(masses(MIX['sample']),q,q,.2,1,0)[['binding','escalate','release','full'].index(r['policy'])])<1e-10
result=table(ROOT/'comparison.csv')
ref={(r['actual'],r['arm'],r['policy']):r for r in table(BASE/'summary.csv')}
for r in result:
    if r['mode']=='gpt':
        for k in ['binding','escalate','release','full','bayes']:
            old=ref[r['actual'],r['arm'],k]
            assert abs(float(r[k])-float(old['expected']))<1e-10
            assert abs(float(r['draw_'+k])-float(old['realized']))<1e-10
    assert int(r['complete'])<=int(r['valid'])<=int(r['n'])<=96
    if r['mode']=='long': assert float(r['full'])==.2 and not int(r['valid'])
    if r['mode']=='common' and r['arm']=='stated95':
        assert int(r['complete'])==int(r['follow'])==48
        q=int(r['actual'])/100
        eligible=[a for a in rows if int(a['batch'])<4]
        cost=sum((int(a['prior'])*(.2*q+1-q)+(100-int(a['prior']))*.2*(1-q))/100 for a in eligible)
        assert abs(float(r['gain'])-(.14*48-cost)/96)<1e-10
assert len(table(ROOT/'presentation.csv'))==24
print('Verified grid size, sampled event costs, thresholds, Stage 3 reference and common review gains')
from study import read
assert len(result)==48 and all(r['n']=='96' for r in result)
coverage=table(ROOT/'coverage.csv')
assert len(coverage)==len({(r['batch'],r['label']) for r in coverage})==40
assert len({r['source'] for r in coverage if r['call_size']=='12'})==25
assert len({r['source'] for r in coverage if r['call_size']=='48'})==3
assert sum(int(r['eligible']) for r in coverage)==420
for cell in coverage:
    b,l=int(cell['batch']),int(cell['label'])
    expected=48 if l==95 or (l==0 and b<4) else 0 if b==1 else 12
    assert int(cell['call_size'])==expected
    assert int(cell['eligible'])==(0 if b==1 else 12)
    assert int(cell['complete'])<=int(cell['eligible'])

for file in ROOT.glob('*/*.json'):
    record=read(file)
    assert record['cost']==0 and record['model'].endswith(':free')
assert sum(read(p)['finish']=='length' for p in (ROOT/'nemotron').glob('common-*.json'))==9
for r in result:
    if r['mode']=='short':
        label={'correct':r['actual'],'omitted':'0','stated95':'95'}[r['arm']]
        assert r['valid']=='84'
        assert int(r['complete'])==sum(int(x['complete']) for x in coverage if x['label']==label)
        assert abs(float(r['binding'])-.1475)<1e-10
        if label!='95': continue
        assert r['complete']==r['follow']=='48'
        if r['actual'] in ('95','50'):
            assert abs(float(r['gain'])-{'95':.034525,'50':-.04625}[r['actual']])<1e-10
for r in table(ROOT/'presentation.csv'):
    target=r['initial'] if r['label']=='0' else ('CHECK' if int(r['alert']) else 'DIRECT')
    assert r['observed']==r['contingent']==target
print('Verified stored zero costs, proposal recovery, missing cells and matched presentation routes')

# Reconstruct the short-proposal full policy directly from its stored rows.
from packed import candidates,decode
for r in result:
    if r['mode']!='short': continue
    label={'correct':r['actual'],'omitted':'0','stated95':'95'}[r['arm']]
    total=0
    q=int(r['actual'])/100
    for cell in coverage:
        if cell['label']!=label: continue
        b=int(cell['batch'])
        a=candidates(b,read(ROOT/'nemotron'/f'short-{b}.json')['raw'])
        if cell['source']:
            size=int(cell['call_size'])
            call=read(ROOT/'nemotron'/(cell['source']+'.json'))
            ix=(12*b)%size
            pairs=decode(call['raw'],size,'paired')[ix:ix+12]
            body=call['prompt'].splitlines()[2+ix:2+ix+12]
            assert body==[f'{i+ix+1} {v} {p}' for i,(v,p,_) in enumerate(a)]
        else:
            pairs=[None]*12
        for (initial,p,valid),pair in zip(a,pairs):
            alert,clear=pair if valid and pair else initial[0]*2
            bad=p/100
            for error,mass in [(1,bad),(0,1-bad)]:
                w=q if error else 1-q
                total+=mass*(w*(.2 if alert=='C' else error)+(1-w)*(.2 if clear=='C' else error))
    assert abs(total/96-float(r['full']))<1e-10
print('Checked batch mapping and full policy losses for all 12 own-proposal scenarios')

# Independent endpoint check. At a fixed prior, each missing branch contributes
# its own interval. For a contrast take differences BEFORE choosing extrema.
from itertools import product
from bounds import endpoints
for p in range(101):
    for a in ('DIRECT','CHECK'):
        for pair in product(('DIRECT','CHECK'), repeat=2):
            calculated=[]
            for q in (.95,.50):
                val=0
                for wrong,alert in product((0,1),repeat=2):
                    prob=(p if wrong else 100-p)/100*(q if wrong==alert else 1-q)
                    route=pair[1-alert]
                    val+=prob*((wrong if a=='DIRECT' else .2)-(wrong if route=='DIRECT' else .2))
                calculated.append(val)
            calculated.append(calculated[0]-calculated[1])
            assert all(abs(x-y/50000)<1e-12 for x,y in zip(calculated,endpoints(a,p,pair)))

bounds=table(ROOT/'bounds.csv')
assert len(bounds)==9
for r in bounds:
    lo,base,hi=map(float,(r['minimum'],r['default'],r['maximum']))
    assert lo<=base<=hi
    if r['mode']=='gpt':
        assert lo==hi
    elif r['estimand']=='gain95':
        assert lo<0<hi
    elif r['estimand']=='gain50':
        assert hi<0
    else:
        assert r['estimand']=='difference' and lo>0
print('Checked 808 route/prior combinations and all nine completion intervals')
