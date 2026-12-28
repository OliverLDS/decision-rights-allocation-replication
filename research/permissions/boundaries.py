"""Post hoc break-even calculations for the observed fixed 95% strategy."""
import csv
from history import ROOT,write

with (ROOT/'cases.csv').open() as stream:
    rows=[r for r in csv.DictReader(stream) if r['arm']=='stated95' and r['actual']=='95']
assert len(rows)==96
assert all(r['alert_route']=='CHECK' and r['clear_route']=='DIRECT' for r in rows)
def gross(q):
    # A wrong slot generates an alert with probability q, and a correct one with 1-q.
    escalation=release=0
    for r in rows:
        p=int(r['prior'])/100
        if r['initial']=='DIRECT':
            escalation+=.8*p*q-.2*(1-p)*(1-q)
        else:
            release+=.2*(1-p)*q-.8*p*(1-q)
    return dict(escalate=escalation/96, release=release/96,full=(escalation+release)/96)

out=[]
for k,value in gross(0).items():
    slope=gross(1)[k]-value
    threshold=-value/slope
    assert abs(gross(threshold)[k])<1e-12
    out.append(dict(policy=k,intercept=value,slope=slope,threshold=threshold,saving_at_70=gross(.70)[k]))
with (ROOT/'summary.csv').open() as f:
    for r in csv.DictReader(f):
        if r['arm']=='stated95' and r['policy'] in gross(0):
            assert abs(gross(int(r['actual'])/100)[r['policy']]-float(r['savings']))<1e-10
write('boundaries.csv',out)
