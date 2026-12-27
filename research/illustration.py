"""Population quadrature for the Round 8 model. Run from the repository root."""
from math import exp, pi, sqrt, fsum
from pathlib import Path


def component(p, slope, steps=50):
    # Standard normal grid on [-9,9]. Calibrate separately by observable state.
    grid = [(i / steps, exp(-0.5 * (i / steps)**2) / (steps * sqrt(2*pi)))
            for i in range(-9*steps, 9*steps+1)]
    lo, hi = -15, 15
    for _ in range(55):
        b = (lo + hi) / 2
        pairs = [(z, w, 1/(1+exp(-b-slope*z))) for z, w in grid]
        rate = fsum(w*q for z, w, q in pairs)
        if rate < p:
            lo = b
        else:
            hi = b
    assert abs(rate-p) < 1e-12
    value = 0.25 * fsum(z*w*q for z, w, q in pairs)
    derivative = 0.25 * slope * fsum(w*q*(1-q) for z, w, q in pairs)
    assert abs(value-derivative) < 1e-12
    return value


def gap(s, steps=50):
    return sum(component(p, s, steps) for p in (0.80, 0.35))/2


if __name__ == '__main__':
    rows = ['| Sensitivity | Internal minus external expected loss |',
            '|---:|---:|']
    for s in (-3, -1, -0.5, 0, 0.5, 1, 2, 3):
        v = gap(s)
        assert abs(v-gap(s, 100)) < 1e-11 and abs(v+gap(-s)) < 1e-11
        rows.append(f'| {s} | {v:.5f} |')
    Path('tables/sensitivity.md').write_text('\n'.join(rows)+'\n')
