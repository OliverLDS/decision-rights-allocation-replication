"""Offline exact integration and paired realized replay for the frozen design."""
import json
from statistics import mean
from experiment import ROOT, MODEL, RATES, LABELS, Random, bookings, prompt, RISK, candidates, message, requests, parse
from history import permitted, write, interval, POLICIES

def saved(tag,text):
    record=json.loads((ROOT/f'{tag}.json').read_text())
    assert record['prompt']==text
    assert record['response'].get('returned') in (None,MODEL)
    return record['response']['raw']

def losses(initial,valid,request,prior,q,wrong,alert):
    expected=dict.fromkeys((*POLICIES,'bayes'),0.)
    replay={}
    for signal,(a,b) in enumerate([(q,100-q),(100-q,q)]):
        # Joint probabilities of this signal with a wrong and a correct candidate.
        bad=prior*a
        good=(100-prior)*b
        rule=initial
        if valid and 4*bad!=good:
            rule='CHECK' if 4*bad>good else 'DIRECT'
        routes={k:permitted(initial,request[signal] if valid else None,k) for k in POLICIES}
        routes['bayes']=rule
        for k,route in routes.items():
            expected[k]+=(bad if route=='DIRECT' else (bad+good)/5)/10000
            if (signal==0)==alert:
                replay['draw_'+k]=wrong if route=='DIRECT' else .20
    assert abs(expected['full']+expected['binding']-expected['escalate']-expected['release'])<1e-10
    assert expected['bayes']<=min(expected.values())+1e-10
    return {**expected,**replay}

def evaluate():
    rows=[]
    schedules=set()
    for b in range(8):
        cases=bookings(b)
        raw=saved(f'initial-{b}',prompt(cases))
        items=candidates(b,raw)
        decisions={l:requests(saved(f'review-{b}-{l}',message(items,l))) for l in LABELS}
        live=Random(172000+b)
        noise=Random(173000+b)
        for i,(case,(initial,prior,valid),(slot,_)) in enumerate(zip(cases,items,parse(raw))):
            schedules.add(tuple(case['slots']))
            target=case['slots'][1+int(live.random()<RISK[case['group']])]
            wrong=int(slot!=target)
            u=noise.random()
            for q in RATES:
                alert=u<(q if wrong else 100-q)/100
                for arm,label in [('correct',q),('stated95',95),('omitted',0)]:
                    pair=decisions[label][i]
                    result=losses(initial,valid,pair,prior,q,wrong,alert)
                    rows.append(dict(batch=b,id=i+1,group=case['group'],initial=initial,prior=prior,
                                     valid=int(valid),actual=q,arm=arm,alert_route=pair[0],clear_route=pair[1],
                                     wrong=wrong,alert=int(alert),**result))
    assert len(schedules)==96 and len(rows)==1152
    write('cases.csv',rows)
    return rows

def summarize(rows):
    output=[]
    diagnostics=[]
    for q in RATES:
        for arm in ('correct','stated95','omitted'):
            subset=[r for r in rows if r['actual']==q and r['arm']==arm]
            complete=[r for r in subset if r['valid'] and r['alert_route'] and r['clear_route']]
            diagnostics.append(dict(actual=q,arm=arm,n_complete=len(complete),
                                    gain_complete=mean(r['binding']-r['full'] for r in complete) if complete else None,
                                    help_both=sum(r['full']<r['binding']-1e-12 for r in subset),
                                    harm_both=sum(r['full']>r['binding']+1e-12 for r in subset)))
            for policy in (*POLICIES,'bayes'):
                def savings(b):
                    return mean(r['binding']-r[policy] for r in subset if r['batch']==b)
                gains=[savings(b) for b in range(8)]
                low,high=interval(gains)
                output.append(dict(actual=q,arm=arm,policy=policy,expected=mean(r[policy] for r in subset),
                                   savings=mean(gains),low=low,high=high,
                                   realized=mean(r['draw_'+policy] for r in subset)))
    write('summary.csv',output)
    write('sensitivity.csv',diagnostics)
    for r in output:
        if r['policy']=='full':
            print(r['actual'],r['arm'],*[round(r[k],5) for k in ('expected','savings','low','high','realized')])
    def penalty(q,b):
        group=[r for r in rows if r['actual']==q and r['batch']==b]
        return mean(r['full'] for r in group if r['arm']=='stated95')-mean(r['full'] for r in group if r['arm']=='correct')
    effect=[penalty(50,b)-penalty(95,b) for b in range(8)]
    print('Interaction',mean(effect),interval(effect))
    print('Initial proposals',sum(r['valid'] for r in rows[::12]))
    print('Valid contingent choices',sum(bool(v) for b in range(8) for l in LABELS
        for pair in requests(json.loads((ROOT/f'review-{b}-{l}.json').read_text())['response']['raw']) for v in pair))

if __name__=='__main__':
    summarize(evaluate())
