"""Generate the two revision tables and instrument table from offline scoring."""
from pathlib import Path
import csv
from decimal import Decimal, ROUND_HALF_UP

root=Path(__file__).resolve().parent

def read(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))

def write(name,lines):
    (root.parent/'tables'/f'{name}.md').write_text('\n'.join(lines)+'\n')

def number(v):
    if float(v)==0:
        return '0'
    return str(Decimal(v).quantize(Decimal('0.00001'),rounding=ROUND_HALF_UP)).replace('-','−')

lines=['| Permission | Changes | Mean loss | Saving | 95% interval for saving |',
       '|:---------------------|-----------:|-------------:|-------------:|----------------------------:|']
names=dict(binding='Binding',escalate='Escalation only',release='Release only',full='Both')
for row in read('permissions/historical.csv'):
    name=names[row['policy']]
    interval='' if name=='Binding' else f"[{number(row['low'])}, {number(row['high'])}] "
    lines.append(f"| {name} | {row['changes']} | {number(row['loss'])} | {number(row['savings'])} | {interval}|")
write('observed',lines)

lines=['| True accuracy | Stated accuracy | Escalation only | Release only | Both | Bayesian rule |',
       '|---|---|---:|---:|---:|---:|']
values={(r['actual'],r['arm'],r['policy']):number(r['savings']) for r in read('permissions/summary.csv')}
for q in ('95','80','60','50'):
    for label in dict.fromkeys((q,'95')):
        arm='correct' if q==label else 'stated95'
        entries=[values[q,arm,k] for k in ('escalate','release','full','bayes')]
        lines.append(f'| {q}% | {label}% | ' + ' | '.join(entries)+' |')
write('reliability',lines)

lines=['| Procedure | Action correct | Assignment correct | Flips by role |','|---|---:|---:|---:|']
for key,fmt,label in [('local','letter','Gemma, letter'),('local','name','Gemma, name'),
                      ('free3','name','Nemotron, batched names')]:
    rows={r['role']:r for r in read(f'booking/{key}_summary.csv') if r['format']==fmt}
    a,b=rows['action'],rows['assignment']
    assert a['valid']==b['valid']=='16'
    lines.append(f"| {label} | {a['correct']}/16 | {b['correct']}/16 | {a['flips']}, {b['flips']} |")
write('formats',lines)
