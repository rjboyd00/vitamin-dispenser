"""Account for all commands. Paired bootstrap blocks are the 12 random seeds, not individual turns."""
from port_261231_0112 import *
from audit_261231_0111 import archive,bounds,ALL,save
from partial_261231_0112 import LIGHT
from score_261230_1442 import paired
from functools import lru_cache
oldkeys={p['signature'] for p in OLDER}
newkeys={p['signature'] for p in NEW}
smallkeys={p['signature'] for p in LIGHT}
tags='motion pitch slope contour single slant loaded throat focus tune spacing isolated verify refine friction outlet reduced stress'.split()
@lru_cache(None)
def rows(tag):
    output=[]
    for key,g in group(records(tag),'design','signature','case','us').items():
        z=fill(g)
        assert float(g[0]['initial_mm'])==0
        retained=[int(t['stock'])-int(t['deck_n'])-sum(int(v['drops']) for v in g[:j]) for j,t in enumerate(g)]
        stages=Counter('bare' if not int(t['deck_n']) else 'far' if float(t['tip'])< -20 else 'mid' if float(t['tip'])< -9 else 'near' if float(t['tip'])<0 else 'overlip' for t in g if empty(t))
        assert sum(stages.values())==z['miss']
        assert all(stages[k]==z[k] for k in ('bare','far','mid','near'))
        output.append(dict(**z,raw5=int(len(g)==5 and all(t["status"]=="complete" and t["drops"]=="1" for t in g)),stage=tag,stock=int(g[0]['stock']),retained=retained[0],supply='restricted' if retained[0] else 'clear',retained_change=int(min(retained)!=max(retained)),lip=stages['overlip'],supply_clear=int(not retained[0]),anylip=int(bool(stages['overlip'])),short20=int(bool(z['far'])),unattempted=z['cycles']-z['turns']))
    return output
def totals(z,keys='design'):
    out=[]
    for k,t in group(z,*keys.split()).items():
        x=tally(t,keys)[0]
        for f in ['raw5','supply_clear','retained_change','lip','stall','pending','anylip','unattempted','seated']:
            x[f]=sum(r[f] for r in t)
        x['planned']=sum(r['cycles'] for r in t)
        out.append(x)
    return out
def selected(tag,name):
    return [r for r in rows(tag) if r['design']==name]
def reduced():
    # Link reduced loads by their parent layout. Full stock classification is fixed before comparison.
    old={r['signature']:r for r in rows('verify') if r['design']==REF}
    small={p['signature']:p['parent'] for p in LIGHT}
    return [dict(r,parent_supply=old[small[r['signature']]]['supply']) for r in rows('reduced')]
def size():
    variant=records('dimensions')
    assert len(variant)==216
    orig=selected('verify',REF)
    def levels(a,b):
        assert len(a)==len(b)==72 and a.keys()==b.keys()
        return dict(clear=sum(b.values()),opened=sum(b[k] and not a[k] for k in b),newly_blocked=sum(a[k] and not b[k] for k in b))
    a={r['signature']:r['supply_clear'] for r in orig}
    v=[dict(trial='original',**levels(a,a))]
    for alt in ('short','slim','both'):
        b={r['signature']:int(r['stock']==r['deck_n']) for r in variant if r['pill'].endswith('_'+alt)}
        v.append(dict(trial=alt,**levels(a,b)))
    return v
def compare():
    out=[]
    for tag in ['verify','refine','friction','outlet']:
        initial=selected(tag if tag!='outlet' else 'verify',REF if tag!='outlet' else SYNC)
        for a in [SYNC,CAND,FINE] if tag!='outlet' else [FLUSH,WIDE]:
            for k in ('passed','strict','press','stop','short20','anylip','supply_clear'):
                out.append(dict(stage=tag,versus=initial[0]['design'],design=a,**paired(initial,selected(tag,a),k)))
    return out
def condition():
    q=[]
    for tag in ('verify','refine','friction'):
        for i in totals([r for r in rows(tag) if r['seed']<=155404]):
            q.append(dict(stage=tag,**i))
    for tag,source in [('verify','outlet'),('verify','reduced'),('refine','stress'),('friction','stress')]:
        for a in [WIDE,CAND]:
            if source=='outlet' and a!=WIDE or source=='reduced' and a!=CAND:continue
            chosen=[r for r in rows(source) if r['seed']<=155404 and r['design']==a and r['case']==(ALT if tag=='friction' else OFF) and r['us']==(5 if tag=='refine' else 12.5)]
            x,=totals(chosen)
            assert x['starts']==24
            if a==CAND:x['design']+='_seven'
            q.append(dict(stage=tag,**x))
    return q
def run_audit():
    archive()
    assert len(rows('verify'))==288
    for tag in ('verify','outlet','refine','friction','reduced'):
        for k,g in group(rows(tag),'design').items():
            assert {r['signature'] for r in g}==({'reduced':smallkeys,'refine':{p['signature'] for p in SENS},'friction':{p['signature'] for p in SENS}}.get(tag,newkeys))
    for name in ('verify','refine','friction','reduced'):
        print(name,[(i['design'],i['starts'],i['passed'],i['strict'],i['far'],i['lip'],i['press'],i['stop']) for i in totals(rows(name))])
    assert all(len({r['retained'] for r in g})==1 for g in group(rows('verify'),'signature').values())
    assert all(not r['retained_change'] for r in rows('verify'))
    summary=[r for t in tags for r in totals(rows(t),'stage design case us cycles')]
    assert {r['design'] for r in summary}==set(ALL+[FLUSH,WIDE])
    stalled=[]
    for r in records('verify'):
        if r['status']!='complete' or (r['seat']=='-1' and float(r['tip'])>=24):
            stalled.append({k:r[k] for k in 'design pill seed turn status seat deck_id tip plan elev closure_s end_s'.split()})
    steep=[r for r in stalled if r['design'] in (CAND,FINE) and r['seat']=='-1' and float(r['tip'])>=24]
    assert len(steep)==26 and all(x['status']=='stall' for x in steep)
    save('stall_locations',stalled)
    save('summary',summary)
    save('per_fill',[r for t in tags for r in rows(t)])
    save('dimensions',size())
    save('supply',totals(rows('verify'),'design supply'))
    save('paired',compare())
    save('outlet',totals(selected('verify',SYNC)+rows('outlet')))
    save('sensitivity',condition())
    save('seven',totals(reduced(),'design parent_supply'))
    save('port_bounds',[dict(design=a,**bounds(a)) for a in [FLUSH,WIDE]])
    print('starts',sum(r['starts'] for r in summary),'commands',sum(r['turns'] for r in summary),'plus 216 size probes')
if __name__=='__main__':run_audit()
