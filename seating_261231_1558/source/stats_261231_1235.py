"""Match by actual pile and treat an interrupted command as failure of the run."""
from bell_261231_1234 import *
from passive_261231_1236 import SHORTCAM,STATIC,RETEST
from score_261230_1442 import paired
from functools import lru_cache
DEVELOPMENT=dict(screen=12*len(FIRST),lever=len(NEXT)*8,pulse=len(PULSE)*8,clutch=len(GATED)*8,taper=len(TRIAL)*12,slide=(len(SLIDES)+2)*8)
VERIFY=dict(latecone=24,passive=72,held=48*8,extras=48*2,fine=48,softer=48,smallfine=24,smallsoft=24)
LABEL={STATIC:'Fixed V 12',SHORTCAM:'Drum cam V 12',CAND:'No shelf, original neck',BARE:'No shelf, 30 mm',
FIX:'Fixed V 13.5',FULL:'Continuous V 13.5',CAM:'Drum cam V 13.5',
SENSE:'Demand V 13.5',TAPERED:'Demand V 13.5, taper',
SLIM:'Demand V 12',NARROW:'Demand V 12, taper',SIDE:'Demand side 12',WIDE:'Circular 30 mm'}
DESIGNS=[CAND,BARE,FIX,FULL,CAM,SENSE,TAPERED,SLIM,NARROW,SIDE]
@lru_cache(None)
def read(tag):
    grouped=group(records(tag),'design','signature','case','us')
    assert len(grouped)=={**DEVELOPMENT,**VERIFY}[tag],(tag,len(grouped))
    out=[]
    for k,g in grouped.items():
        row=evaluate(g)
        n=int(row['cycles'])
        assert all(t['case'].endswith('_quiet') for t in g)
        # Through is sampled at 2.5 ms, deck_n is computed at actual closure.
        warning=sum(t['through']!=t['deck_n'] for t in g)
        good7=row['metered'] and row['strict']
        # A distinct capsule reaching below the bottle neck after the first closure
        # is different from a distinct one arriving at the stairs after that closure.
        out.append(dict(stage=tag,**row,strict7=int(good7),closure_diffs=warning,
            front_stuck=int(any(int(u['in_stage'])>0 and int(u['on_stair'])==0 and empty(u) for u in g)),
            neck1=int(g[0]['cleared']),burst_count=int(g[-1].get('bursts',0)),
            first5=int(n>=5 and sum(int(u['clean']) for u in g[:5])==5),
            refed_clean=int(row['passed'] and row['fed']),dry_end=int(row['last']==0 and row['tail']>0),
            later=int(g[-1]['visitors'])-int(g[0]['visitors']),poor=int(bool(row['over'] or row['stop'] or row['press']))))
    return out
def overall(rows,keys='design'):
    out=[]
    for key,g in group(rows,*keys.split()).items():
        r=summaryflow(g,keys)[0]
        for k in ('first5','strict7','front_stuck','closure_diffs','refed_clean','dry_end','poor'):
            r[k]=sum(x[k] for x in g)
        for k in ('neck1','burst_count','later'):
            r[k]=median(x[k] for x in g)
        r['name']=LABEL.get(r['design'],r['design'])
        out.append(r)
    return out
def compare():
    data=read('held')+read('extras')
    sets={k:[a for a in data if a['design']==k] for k in DESIGNS}
    assert all({t['signature'] for t in g}=={p['signature'] for p in VALID} for g in sets.values())
    comps=[]
    for a,b in [(CAND,BARE),(BARE,SLIM),(BARE,SIDE),(BARE,NARROW),(FIX,FULL),(FIX,CAM),(FIX,SENSE),(FULL,SENSE),(CAM,SENSE),(SENSE,SLIM),(SENSE,TAPERED),(SLIM,NARROW),(SLIM,SIDE)]:
        for k in ('passed','metered','strict7','isolated','allclear','press','stop','fed','front_stuck'):
            comps.append(dict(baseline=a,change=b,**paired(sets[a],sets[b],k)))
    return comps
def tests():
    out=[]
    for stage,data in [('base',read('held')+read('extras')),('fine',read('fine')+read('smallfine')),('soft',read('softer')+read('smallsoft'))]:
        for t in overall([x for x in data if x['seed']<=155502 and x['design'] in (BARE,CAM,SENSE,NARROW,SLIM,SIDE)]):
            assert t['starts']==12
            out.append(dict(probe=stage,**t))
    return out
def save(tag,items):
    path=ROOT/'analysis'/f'{tag}_{stamp()}.csv'
    with path.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(items[0]))
        writer.writeheader();writer.writerows(items)
    print(path.name,len(items))
def bounds(arm):
    cfg=cases[arm]
    parts=shape(arm,'H24')
    ranges=[]
    for o in parts:
        v=np.array(o['vertices'],float)
        a=v.min(0);b=v.max(0)
        if o['rotor']:
            rad=np.hypot(v[:,0],v[:,2]).max()
            a[[0,2]]=-rad;b[[0,2]]=rad
        if o['move'] in (1,2) or o['move']==3 and cfg.lift<=1:
            amp=np.array([0,abs(cfg.ry),abs(cfg.rz)])*(1 if o['move']!=3 else cfg.lift)
            a-=amp;b+=amp
        if arm in SLIDES and o['id']>=130:
            if o['move']==3:b[0]+=cfg.lift-10
            else:a[0]-=cfg.lift-10
        ranges.append((a,b))
    gaps=[]
    for i,o in enumerate(parts):
        if o['id']<130:continue
        a,b=ranges[i]
        for j,u in enumerate(parts):
            if j!=i:
                c,d=ranges[j]
                gaps.append(max(np.maximum(a-d,c-b)))
    assert not gaps or min(gaps)>.19,(arm,min(gaps))
    return len(gaps),round(min(gaps),4) if gaps else ''
def parameters():
    arms=list(dict.fromkeys(FIRST+NEXT+PULSE+GATED+TRIAL+CONTROL+SLIDES+[SIDE,SLIM,SHORTCAM,STATIC]))
    out=[]
    for a in arms:
        sh=STAGES.get(a,Shelf('none',throat=23.8 if a==CAND else 30))
        c=cases[a];parts=shape(a,'H24')
        groups=[v['move'] for v in parts if v['id']>=130]
        coupling='absent' if not groups else 'fixed' if not any(groups) else 'demand' if c.push<0 else 'cam' if c.push>0 else 'continuous'
        tests,gap=bounds(a)
        out.append(dict(design=a,form=sh.form,half_motion='opposite x' if a in SLIDES else 'y and z',coupling=coupling,
          lower_opening=sh.throat,tapered=int(a in TAPER),stop_gap=sh.gap-2*(c.lift-10) if a in SLIDES else sh.gap,
          maximum_gap=sh.gap,bottom_z=sh.bottom,slope=sh.slope,groups=' '.join(map(str,groups)),gain=c.lift if 3 in groups and a not in SLIDES else '',
          half_window_deg=max(0,c.push),trigger_count=max(0,-c.push),comparisons=tests,minimum_bound=gap,
          stair_hz=c.hz,stair_rise=c.rise,dy=c.ry,dz=c.rz,phase_lag=(c.delay-1090 if c.delay>=1000 else -90)))
    return out
if __name__=='__main__':
    tables={name:read(name) for name in [*DEVELOPMENT,*VERIFY]}
    p=parameters()
    everything=sum(tables.values(),[])
    assert {r['design'] for r in p}=={r['design'] for r in everything}
    save('geometry',p)
    save('by_fill',everything)
    save('screening',overall(sum((tables[t] for t in DEVELOPMENT),[]),'stage design'))
    save('validation',overall(tables['held']+tables['extras']))
    save('matched',compare())
    save('sensitivity',tests())
    save('sensorless',overall(tables['passive']))
    save('posthoc',overall([x for x in tables['passive'] if x['design']==SLIM]+tables['latecone']))
    print('All',len(everything),sum(r['turns'] for r in everything),'diffs',sum(r['closure_diffs'] for r in everything),'multi',sum(r['multi'] for r in everything))
