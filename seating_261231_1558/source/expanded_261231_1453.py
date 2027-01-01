"""Matched denominators for saw shape and hopper variations. No simulations on import."""
from promote_261231_1448 import *
from common_261231_1452 import QUARTER
from contours_261231_1454 import CURVES
import hopper_trials_261231_1447 as hp
from pathlib import Path
import itertools,sys
from statistics import median
from math import isclose
from functools import lru_cache

COLS='starts passed strict metered raw press stop dry multi miss turns exit over isolated'.split()
OUT=ROOT/'analysis'
@lru_cache(None)
def rows(tag):
    grouped=group(records(tag),'design','signature')
    out=[]
    for (a,s),cmds in grouped.items():
        r=evaluate(cmds)
        assert all(t['case']==(ALT if tag=='soft' else OFF) and float(t['initial_mm'])==0 for t in cmds)
        assert len({t['exited'] for t in cmds if t['drops']=='1'})==sum(t['drops']=='1' for t in cmds)
        dry=[t for t in cmds if empty(t) and int(t['on_stair'])==0 and int(t['in_stage'])>0]
        r.update(empty_store=len(dry),inventory_starved=int(bool(dry)),pressure_turns=sum(max(float(t['feed_ms']),float(t['pinch_ms']))>=10 for t in cmds),startup=int(float(cmds[0]['startup_ms'])>=10))
        if tag.startswith('hopper'):
            for t in cmds:
                x,y,z,n=map(lambda k:int(t[k]),('one_ticks','two_ticks','dry_ticks','load_ticks'))
                assert x+y<=z<=n<=224
            r.update(span_miss=sum(int(t['one_ticks'])+int(t['two_ticks'])>=112 for t in dry),dry_ms=2.5*sum(int(t['dry_ticks'])for t in cmds),dwell_ms=2.5*sum(int(t['load_ticks'])for t in cmds),longest_span_ms=2.5*max(int(t['span_run_ticks'])for t in cmds),direct_ms=2.5*sum(int(t['one_ticks'])for t in cmds),chain_ms=2.5*sum(int(t['two_ticks'])for t in cmds))
        out.append(r)
    return out

def ensure(tag,names,packs,us,commands):
    r=rows(tag)
    assert len(r)==len(names)*len(packs),(tag,len(r),len(names)*len(packs))
    assert set(x['design'] for x in r)==set(names)
    assert all(x['us']==us and x['cycles']==commands and x['case']==OFF for x in r)
    for g in group(r,'design').values():assert {u['signature'] for u in g}=={u['signature'] for u in packs}
    return r
def save(name,data,stamp_):
    f=OUT/f'{name}_{stamp_}.csv'
    assert len(data)>0
    with f.open('x',newline='')as s:
        w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in data for k in r)))
        w.writeheader();w.writerows(data)
    print(f.name,len(data))
    return f
def tally_group(rs):
    return dict(starts=len(rs),**{k:sum(r[k] for r in rs) for k in COLS[1:]+['empty_store','inventory_starved','pressure_turns','startup']},
        median_peak=median(r['peak_on'] for r in rs),median_visitors=median(r['visitors'] for r in rs),
        **({k:sum(r[k]for r in rs)for k in ('span_miss','dry_ms','dwell_ms','direct_ms','chain_ms')} if 'span_miss' in rs[0] else {}))
def isolate():
    r=ensure('shapes',DESIGNS_X,SUBSET,25,1)
    def score(names):
        assert len(set(names))==len(names)
        q=[item for item in r if item['design'] in names]
        assert len(q)==12*len(names)
        return tally_group(q)
    srows=[dict(design=k,**asdict(s),pitch=round(RUN/s.n,5),offset=round(RUN/s.n*s.frac,5),**score([k]))for k,s in SAWS.items()]
    balances=[]
    def line(label,level,items):
        balances.append(dict(factor=label,level=level,**score([s.tag for s in items])))
    for n in [2,3,4,5,6,8]:
        for p in ('saw','reverse'):
            line('teeth_'+p,n,[Saw(n,p,h) for h in (2.7,4.5,6.)])
    for h in [2.7,4.5,6.]:
        line('relief',h,[Saw(n,p,h) for n,p in product([2,3,4,5,6,8],['saw','reverse'])])
    for p in PROFILES:
        line('profile',p,[Saw(n,p,h) for n,h in product((2,3,4,5,6,8),(2.7,4.5,6.))])
    modes=[(115,-1,2.7,1.25),(115,1,2.7,1.25),(115,90,2.7,1.25),(0,-1,2.3,2.3),(60,-1,2.7,1.25),(90,-1,2.7,1.25)]
    motions=[Saw(n,p,4.5 if n<4 else 2.7,hz=hz,beta=b,phase=ph,dy=y,dz=z) for n,p,hz,(b,ph,y,z) in product((2,3,5),('saw','reverse'),(9,12,15,18,21),modes)]
    for hz in [9,12,15,18,21]:line('Hz',hz,[s for s in motions if s.hz==hz])
    for b,ph,y,z in modes:line('motion',f'b{b}_phase{ph}_Y{y}_Z{z}',[s for s in motions if s.beta==b and s.phase==ph])
    sections=[Saw(n,p,4.5 if n<4 else 2.7,gap=g,bank=v) for n,p,g,v in product((2,3,5),('saw','reverse'),(1.8,2.8,4.4,5.6),(.6,1.,1.4))]
    for g in [1.8,2.8,4.4,5.6]:line('gap',g,[s for s in sections if s.gap==g])
    for v in [.6,1.,1.4]:line('bank',v,[s for s in sections if s.bank==v])
    for f in (0,.25,.5,.75):
        line('offset',f,[Saw(n,p,4.5 if n<5 else 2.7,frac=f) for n,p in product((2,3,4,5,6,8),('saw','reverse'))])
    return srows,balances
def sets(data):
    return {k:list(v) for (k,),v in group(data,'design').items()}
def nominal():
    p=ensure('profilecheck',promote(),MATCHED,12.5,8)
    b=ensure('common',[SLIM,chosen(),QUARTER],MATCHED,12.5,8)
    return p+b+ensure("curves",CURVES,MATCHED,12.5,8)
def compare_all():
    dev=ensure('profilepile',candidates(),SAMPLE,25,6)
    ref=nominal()
    one=ensure('hopper',hp.HOPPERS,SENS1,25,5)
    two=ensure('hoppercheck',hp.pick(),MATCHED,12.5,8)
    groups={'teeth_screen':dev,'teeth_new':ref,'hopper_screen':one,'hopper_new':two}
    result=[]
    for stage,rr in groups.items():
        for arm,items in sets(rr).items():
            result.append(dict(stage=stage,design=arm,**(asdict(SAWS[arm]) if arm in SAWS else {}),**tally_group(items)))
    check=sets(ref)[Saw().tag]
    alt=sets(two)['hp_straight_alt']
    assert all({r['signature']:r[k] for r in check}=={r['signature']:r[k] for r in alt} for k in COLS[1:]+['signature','peak_on','maxmm','strict'])
    diff=[]
    def contrast(g,a,b,label):
        for m in ('passed','strict','metered','raw','inventory_starved','press','stop','over'):
            diff.append(dict(stage=label,baseline=a,change=b,**paired(g[a],g[b],m)))
    g=sets(ref)
    for a in g:
        if a!=Saw().tag:contrast(g,Saw().tag,a,'teeth_new')
        if a in SAWS and SAWS[a].profile=='saw' and SAWS[a].n!=5:contrast(g,a,mate(a),'teeth_new')
    for label,rr in [('hopper_screen',one),('hopper_new',two)]:
        gg=sets(rr)
        for base,alt in hp.PAIRS.values():
            if base in gg:contrast(gg,base,alt,label)
    for j in range(2):contrast(sets(two),hp.pick()[j],hp.pick()[2+j],'hopper_shape')
    return result,diff
if __name__=='__main__':
    when=stamp()
    if 'isolated' in sys.argv:
        s,b=isolate()
        save('all_shapes',s,when);save('matched_factors',b,when)
        for t in b:print(*[t[k] for k in ['factor','level','passed','starts']])
    if 'loaded' in sys.argv:
        r,d=compare_all()
        save('loaded_shapes',r,when);save('paired_shapes',d,when)
        save('shape_starts',[dict(run=tag,**x)for tag in ('profilepile','profilecheck','common','curves','hopper','hoppercheck')for x in rows(tag)],when)
        for t in r:
            if 'new' in t['stage']:print(t['design'],*[t[k] for k in ('starts','passed','strict','metered','press','stop','miss','empty_store')])
