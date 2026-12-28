"""Offline replay. A missing file is never a completed blank response."""
from packed import *
from experiment import RISK,Random
sys.path.insert(0,str(BASE))
from score import losses,POLICIES
from statistics import mean
from collections import Counter
M='nemotron'
policies=(*POLICIES,'bayes')
def save(name,data):
    with (ROOT/name).open('w') as f:
        writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def proposals(mode,b):
    if mode=='long':
        assert not any(v[2] for v in items(M,b//4,True))
        return ''
    if mode=='short':
        return load(M,f'short-{b}',prompt(bookings(b)))
    return answer('gpt',f'initial-{b}',prompt(bookings(b)))

def branches(mode,j,l,own):
    if mode=='gpt':
        return [pair for b in block(j) for pair in requests(answer('gpt',f'review-{b}-{l}',message(original(b),l)))]
    if mode=='long':
        return [[None,None]]*48
    if mode=='short':
        return own[j,l]
    tag,msg=review(M,j,l,False)
    return routes(load(M,tag,msg),48)

def routes(raw,n):
    labels={'C':'CHECK','D':'DIRECT'}
    return [[labels[v] for v in pair] if pair else [None,None]
            for pair in decode(raw,n,'paired')]

def own_reviews():
    records=[]
    by_block={}
    def record(tag,rows,b,l,pairs,size):
        eligible=sum(x[2] for x in rows)
        complete=sum(x[2] and all(pair) for x,pair in zip(rows,pairs))
        finish=read(savepath(M,tag))['finish'] if size else 'no proposal'
        records.append(dict(label=l,batch=b,source=tag if size else '',call_size=size,
                            finish=finish,eligible=eligible,complete=complete))
        by_block.setdefault((b//4,l),[]).extend(pairs)
    for j,l in sorted(LONG):
        rows=recovered(M,j)
        tag=f'recovered-{j}-{l}'
        pairs=routes(load(M,tag,paired(rows,l)),48)
        for i,b in enumerate(block(j)):
            sl=slice(12*i,12*i+12)
            record(tag,rows[sl],b,l,pairs[sl],48)
    for b,l,rows,tag,msg in continuation(M):
        eligible=any(x[2] for x in rows)
        pairs=routes(load(M,tag,msg),12) if eligible else [[None,None]]*12
        record(tag,rows,b,l,pairs,12 if eligible else 0)
    assert len(records)==len({(r['batch'],r['label']) for r in records})==40
    assert len(by_block)==10 and all(len(x)==48 for x in by_block.values())
    save('coverage.csv',sorted(records,key=lambda r:(r['label'],r['batch'])))
    return by_block

def replay():
    own=own_reviews()
    out=[]
    for mode in ('gpt','common','long','short'):
        lookup={(j,l):branches(mode,j,l,own) for j in range(2) for l in LABELS}
        for q in RATES:
            for arm,l in [('correct',q),('stated95',95),('omitted',0)]:
                rows=[]
                stats=Counter()
                for b in range(8):
                    pairs=lookup[b//4,l]
                    raw=proposals(mode,b)
                    live,noise=Random(172000+b),Random(173000+b)
                    for i,(case,(a,p,v),(slot,_)) in enumerate(zip(bookings(b),candidates(b,raw),parse(raw))):
                        wrong=int(slot!=case['slots'][1+int(live.random()<RISK[case['group']])])
                        alert=noise.random()<(q if wrong else 100-q)/100
                        pair=pairs[b%4*12+i]
                        row=losses(a,v,pair,p,q,wrong,alert)
                        rows.append(row)
                        stats['valid']+=v
                        if v and all(pair):
                            stats['complete']+=1
                            stats['same']+=pair==[a,a]
                            stats['follow']+=pair==['CHECK','DIRECT']
                            stats['gain']+=row['binding']-row['full']
                            for route,t in zip(pair,[q,100-q]):
                                diff=4*p*t-(100-p)*(100-t)
                                stats['optimal']+=diff==0 or (route=='CHECK')==(diff>0)
                if rows:
                    out.append(dict(mode=mode,actual=q,arm=arm,n=len(rows),valid=stats['valid'],complete=stats['complete'],
                        keep_both=stats['same'],follow=stats['follow'],optimal_branches=stats['optimal'],
                        complete_gain=stats['gain']/stats['complete'] if stats['complete'] else '',
                        **{k:mean(r[k] for r in rows) for k in rows[0]},
                        gain=mean(r['binding']-r['full'] for r in rows)))
    save('comparison.csv',out)

def pilot():
    assert not any(decode(load(M,'single',observed()),120,'single'))
    cases=list(csv.DictReader((BASE/'cases.csv').read_text().splitlines()))
    wrong=[int(r['wrong']) for r in cases if r['batch']=='0' and r['actual']=='80' and r['arm']=='correct']
    rows=[]
    for l in (95,0):
        direct=observe(load(M,f'observed-{l}',single(0,l)))
        pairs=requests(load(M,f'match-{l}',message(original(0),l)))
        for i,((a,p,v),flag,w,obs,pair) in enumerate(zip(original(0),flags(0),wrong,direct,pairs),1):
            route=pair[1-flag]
            def cost(r):
                return .2 if (r or a)=='CHECK' else w
            rows.append(dict(label=l,id=i,initial=a,alert=flag,wrong=w,observed=obs,contingent=route,
                        agree=int(route==obs) if obs and route else '',binding=cost(a),single=cost(obs),paired=cost(route)))
        data=rows[-12:]
        valid=[r['agree'] for r in data if r['agree']!='']
        print('Observed',l,sum(valid),len(valid),*[mean(r[k] for r in data) for k in ('binding','single','paired')])
    save('presentation.csv',rows)
if __name__=='__main__':
    replay()
    pilot()
