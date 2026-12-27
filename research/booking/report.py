"""Generate the manuscript's paired probe table from the recovered replay."""
from statistics import mean
import csv
from instrument import ROOT


def read(name):
    with (ROOT/f'recovered_{name}.csv').open() as f:
        return list(csv.DictReader(f))


if __name__=='__main__':
    results=read('cases')
    bounds={r['metric']:r for r in read('missing_bounds')}
    prices=[r for r in read('prices') if r['check']=='0.2']
    assert len(results)==12 and len(prices)==2
    vals={k:mean(float(r[k]) for r in results) for k in bounds if k not in ('gain_check','gain_direct')}
    vals.update({k:float(prices[0][k]) for k in ('gain_check','gain_direct')})
    labels=['Always direct less model routing','Always check less model routing',
            'Model routing less fitted routing','Shared less independent','Permissive less binding']
    lines=['| Loss difference | Replay | Possible range |','|---|---:|---:|']
    for k,label in zip(('gain_direct','gain_check','model_minus_external','shared_gap','binding_gain'),labels):
        lo,hi=float(bounds[k]['minimum']),float(bounds[k]['maximum'])
        assert lo-1e-9<=vals[k]<=hi+1e-9
        vals[k]=round(vals[k],10)+0.0
        lines.append(f'| {label} | {vals[k]:.4f} | [{lo:.4f}, {hi:.4f}] |')
    (ROOT.parent.parent/'tables'/'booking.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
