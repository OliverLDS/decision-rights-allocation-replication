"""Show audit trail without requiring notebook dependencies."""
import json
from statistics import mean
from design import ROOT,passes
from sensitivity import read

logs=[json.loads(l) for l in (ROOT/'responses.jsonl').read_text().splitlines()]
for s in [r for r in logs if r['batch']==0]: print('Screen',s['model'],passes(s['raw']))
for label,ix in [('train',range(1,5)),('test',range(5,21))]:
    calls=[r for r in logs if r['batch'] in ix]
    assert len(calls)==len(ix)
    print(label,'batch count',len(calls),'mean seconds',mean(r['seconds'] for r in calls),
          'blank',sum(not r['raw'].strip() for r in calls),'length',sum(r['finish']=='length' for r in calls))
rows=read('test.csv')
valid=[r for r in rows if r['invalid']=='0']
print('Valid cases',len(valid),'of',len(rows))
for group in [rows,valid]:
    if not group: continue
    print(len(group),'model vs learned decision disagreement',sum(r['joint_retain']!=r['learned_retain'] for r in group),
          'vs disclosed risk rule',sum(r['joint_retain']!=r['risk_retain'] for r in group),
          'losses',[(name,round(mean(float(r[name]) for r in group),5)) for name in ['joint','learned','direct','risk']])
    for v in ('0','1'):
        values=[float(r['direct']) for r in group if r['joint_retain']==v]
        print('model retained',v,'n',len(values),'error',mean(values) if values else None)
print('Primary contrast by batch', [round(float(r['gap']),4) for r in read('batches.csv')])
