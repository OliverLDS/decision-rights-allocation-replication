"""Cross-check disjoint keys, trial accounting, common guard and scoring equivalence."""
from design import ROOT, SERVICE
from sensitivity import read
from math import isclose
import json

def check():
    cal=read('calibration.csv')
    test=read('test.csv')
    audit=read('audit.csv')
    assert len(cal)==48 and len(test)==len(audit)==192
    assert len({(r['start'],r['slots']) for r in cal+test})==240
    for i,(row,ind) in enumerate(zip(test,audit)):
        assert int(row['batch'])==i//12+5 and int(row['id'])==i%12+1
        for k in ('direct','gap','joint','learned','risk'):
            assert isclose(float(row[k]),float(ind[k]),abs_tol=1e-12)
    summary=read('summary.csv')[0]
    contrasts=read('contrasts.csv')
    assert len(contrasts)==5
    for c in contrasts:
        assert isclose(float(c['estimate']),float(summary[c['first']])-float(summary[c['second']]),abs_tol=1e-12)
    for guard,row in zip(read('common_guard.csv'),test):
        if row['invalid']=='1':
            assert all(float(guard[a])==.2 for a in ('joint','direct','risk','learned','available'))
    replies=[json.loads(x) for x in (ROOT/'responses.jsonl').read_text().splitlines()]
    assert all(set(d).isdisjoint(['live','target','answer','key']) for d in replies)
    print(SERVICE or 'openrouter',len(test),'test records pass')

if __name__=='__main__': check()
