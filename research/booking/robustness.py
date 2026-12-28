"""Sharp casewise ranges over missing choices, preserving each shared action across cells."""
import itertools,json,math,sys
from statistics import mean
from instrument import ROOT,write
from sandbox import generate,PRICE,allocate
from evaluate import EST


def possible(row,c):
    choices=('DIRECT','CHECK')
    a=[(v,) if v in choices else choices for v in row['a']]
    # Only correctness enters loss. Direct error is binary.
    x=[(c.dispatch('DIRECT',int(v))['loss'],) if v.isdigit() else (0,1) for v in row['x']]
    rev=row['revision']
    for a0,a1,e0,e1,new in itertools.product(*a,*x,(rev,) if rev in choices else choices):
        def loss(r,e): return e if r=='DIRECT' else PRICE
        old=(a0,a1)[row['chosen']]
        error=(e0,e1)[row['chosen']]
        match=(loss(a0,e0)+loss(a1,e1))/2
        fixed=(e0+e1)/2
        yield dict(gain_direct=fixed-match,gain_check=PRICE-match,
                   model_minus_external=match-loss(allocate(c.public,EST),fixed),
                   shared_gap=match-(match+(loss(a0,e1)+loss(a1,e0))/2)/2,
                   binding_gain=loss(new,error)-loss(old,error))


def ranges(index,prefix=""):
    data=json.loads((ROOT/f'{prefix}bookings{index}.json').read_text())
    assert len(data) in (12,32)
    vals=[list(possible(row,c)) for row,c in zip(data,generate(6211,len(data)))]
    rows=[]
    for k in vals[0][0]:
        lo=mean(min(v[k] for v in group) for group in vals)
        hi=mean(max(v[k] for v in group) for group in vals)
        rows.append(dict(metric=k,minimum=lo,maximum=hi))
    write(prefix+'missing_bounds.csv',rows)
    print(rows)


if __name__=='__main__': ranges(int(sys.argv[1]))
