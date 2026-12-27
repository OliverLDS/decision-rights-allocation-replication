"""Compact paper table with loss under the frozen draw and under the stated probabilities."""
import csv
from pathlib import Path
from design import ROOT as root, SERVICE

table='holdout.md' if not SERVICE else 'holdout_'+SERVICE+'.md'
labels={'direct':'Always direct','check':'Always check','joint':'Model assignment',
        'learned':'Fitted assignment','risk':'Disclosed-risk rule'}
with (root/'policies.csv').open() as f:
    data=list(csv.DictReader(f))
assert len(data)==5
lines=['| Policy | Direct bookings | Observed loss | Expected loss |','|---|---:|---:|---:|']
for r in data:
    lines.append(f"| {labels[r['policy']]} | {r['retained']} | {float(r['observed']):.4f} | {float(r['expected']):.4f} |")
(Path(__file__).resolve().parents[2]/'tables'/table).write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
