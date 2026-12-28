"""Offline policy comparison. Run after analyze.py. No model or network required."""
import csv
from pathlib import Path
from statistics import mean
from math import isclose

ROOT = Path(__file__).resolve().parent


def compare(pairs, cost, overhead=0):
    # pairs are (direct execution probability, error probability) at fixed state.
    direct = mean(e for r,e in pairs)
    selected = mean(r*e + (1-r)*cost for r,e in pairs) + overhead
    gain_check = mean(r*(cost-e) for r,e in pairs) - overhead
    gain_direct = mean((1-r)*(e-cost) for r,e in pairs) - overhead
    assert isclose(gain_direct, direct-selected, abs_tol=1e-12)
    assert isclose(gain_check, cost-selected, abs_tol=1e-12)
    return dict(check=cost, direct=direct, selective=selected,
                gain_over_best=round(min(gain_check,gain_direct),10))


if __name__ == '__main__':
    assert compare([(1,0),(0,1)],0.2)['gain_over_best']==0.1
    assert compare([(1,0),(0,1)],0.2,0.1)['gain_over_best']==0
    assert compare([(0,0),(1,1)],0.2)['gain_over_best']<0
    with (ROOT/'cases.csv').open() as f:
        rows=[d for d in csv.DictReader(f) if d['order']=='balanced']
    assert len({d['case'] for d in rows})==len(rows)==16
    results=[]
    for exposure,cells in [('shared',[(0,0),(1,1)]),('independent',[(0,0),(1,1),(0,1),(1,0)])]:
        pairs=[(float(d[f'retain{j}']),float(d[f'error{k}'])) for d in rows for j,k in cells]
        for cost in [0,0.1,0.2,0.3,0.5,0.7,1]:
            results.append(dict(exposure=exposure,**compare(pairs,cost)))
    with (ROOT/'policy_value.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=results[0],lineterminator='\n')
        out.writeheader()
        out.writerows(results)
