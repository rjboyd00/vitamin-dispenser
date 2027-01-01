"""Use the unobstructed X line of sight across the long aperture. All masks reference Y channels."""
from pathlib import Path
import numpy as np
import pandas as pd
from exercise_270101_1507 import OUT,Monitor,summary,PERIODS
def rotate():
    # Interchange the horizontal coordinates after rotation, so the same hull cut gives Y intervals.
    src=(OUT/'shadow_270101_1505.py').read_text().split("if __name__")[0]
    src=src.replace('for h,z in enumerate(ROWS):','xyz=xyz[:,:,[1,0,2]]\n        for h,z in enumerate(ROWS):')
    ns={'__file__':str(OUT/'shadow_270101_1505.py')}
    exec(compile(src,'shadow','exec'),ns)
    import types
    a=types.SimpleNamespace(**ns)
    for replay,old in [('1504','1505'),('1506','1506')]:
        rows=pd.read_csv(OUT/('observed_270101_'+old+'.csv'))
        with np.load(OUT/('outlet_270101_'+replay+'.npz'))as d:
            for e in rows.itertuples(index=False):
                _,arrays=a.make(e,d);k=str(e.event)
                yield e.event,arrays[k+'index'],arrays[k+'spans']
def profiles(e,idx,s):
    start=int(idx[0]) if len(idx)else 0
    end=int(idx[-1]) if len(idx)else 0
    def view(y,margin=0.,hide=False):
        deep=(y>=s[...,0,None]+margin)&(y<=s[...,1,None]-margin)
        if hide:
            k=np.flatnonzero(np.isfinite(s[0,:,0,0]))
            if not len(k):k=np.flatnonzero(np.isfinite(s[0,:,1,0]))
            deep[:,np.arange(s.shape[1])!=k[0]]=False
        z=np.zeros((end-start+1,2),int)
        z[idx-start]=deep.any(axis=1)@(1<<np.arange(len(y)))
        return z
    y=np.arange(-14,14.1,3.5)
    q=view(y)
    yield 'across9',start,q
    yield 'across15',start,view(np.arange(-14.,14.1,2.))
    yield 'across7',start,view(np.arange(-12.,12.1,4.))
    yield 'one_ray',start,view(np.array([0.]))
    if not e.lower:return
    for name,z in [('shift_plus',view(y+.5)),('shift_minus',view(y-.5)),('edge_loss',view(y,.50)),
                   ('blind_center',q&~16),('blind_pair',q&~24),('half_cover',q&~15),
                   ('dropout',q),('persistent_dark',q|16),('invisible',q*0),('reverse',q[:,::-1])]:
        yield name,start,z
    if e.lower>1:yield 'invisible_second',start,view(y,hide=True)
    yield 'early',max(0,int(e.turn*40-200)),q
    yield 'late',int(e.frames-8),q[:8]
    pulse=q.copy()
    j=len(pulse)//2;pulse[j:j+4]=0
    yield 'flicker',start,pulse
    stretched=np.zeros((len(q)+12,2),dtype=int)
    for off in range(13):stretched[off:off+len(q)]|=q
    yield 'stretch_3ms',start,stretched
def score(events,data):
    cap=int(max(events.query('group=="setting"').full_span_ms)*4)
    for e in events.itertuples(index=False):
        idx,s=data[e.event]
        for name,start,q in profiles(e,idx,s):
            masks=q.tolist()
            for dt in (PERIODS if name in ['across9','across7','across15','one_ray']else [2,4]):
                for phase in range(dt):
                    a=Monitor(dt,cap,phase)
                    a.healthy=name!='persistent_dark'
                    j=(phase-start)%dt
                    first=(start+j-phase)//dt
                    for offset,(top,bottom) in enumerate(masks[j::dt]):
                        a.feed(first+offset,top,bottom,not(name=='dropout'and offset==1))
                    v=a.verdict(e.turn*40,e.frames-1)
                    yield dict(event=e.event,case=e.case,group=e.group,seed=e.seed,truth=e.lower,scenario=name,ms=dt/4,
                        phase_ms=phase/4,top_timed=int(a.healthy and v['single_row']and e.turn>=0 and 500<=v['first_ms']<=1000 and
                            v['span_ms']<=v['cap_ms'] and (e.frames-1-phase-a.upper.end*dt)>=80 and not a.upper.broken),**v)
if __name__=='__main__':
    events=pd.read_csv(OUT/'events_270101_1507.csv.gz')
    data={k:(idx,s)for k,idx,s in rotate()}
    assert len(data)==len(events)
    with open(OUT/'across_270101_1509.npz','xb')as f:np.savez_compressed(f,**{str(k)+a:b for k,v in data.items()for a,b in zip(('index','spans'),v)})
    a=pd.DataFrame(score(events,data))
    assert (a.truth==a.event.map(events.set_index('event').lower)).all()
    per=a.groupby(['scenario','ms','group','event'])[['single_row','top_timed','basic','timed','strict']].mean().reset_index()
    snap=per.drop(columns='event').groupby(['scenario','ms','group']).sum()
    snap['n']=per.groupby(['scenario','ms','group']).size()
    for name,d in [('phase',a),('detail',per),('summary',snap.reset_index())]:
        d.to_csv(OUT/('across_'+name+'_270101_1509.csv.gz'),mode='x',index=False,float_format='%.8g')
    print(snap.reset_index().query('scenario in ["across9","across7","across15","one_ray"] and ms==.5 and group in ["double","other_model","prior_single","repeat_model"]').to_string(index=False))
