"""Exhaustive quarter-millisecond phases. All signatures and faults reuse a mechanical trajectory."""
import numpy as np
import pandas as pd
from pathlib import Path
from guard_270101_1507 import Monitor
OUT=Path(__file__).resolve().parent
NOMINAL=['ideal','center','array']
PERIODS=[1,2,4,8,20,40]
STRESS=['shift_left','shift_right','blind_center','blind_pair','left_half','grazing','stretch_3ms','dropout','stuck_dark','self_test','transparent','hidden_body','early','late','inverted','flicker']
def read_data():
    files=['1505','1506']
    rows=pd.concat([pd.read_csv(OUT/('observed_270101_'+k+'.csv'))for k in files],ignore_index=True)
    earlier=set(rows.query('batch!="wait"')['case'])
    rows['group']=np.select([rows.turn<0,rows.lower==0,rows.lower>1,rows.archived==1,rows.batch!='wait',rows['case'].isin(earlier)],
                             ['no_turn','empty','double','prior_single','setting','repeat_model'],default='other_model')
    assert (rows.lower==rows.bodies_visible).all()
    assert rows.event.is_unique and rows.seed.notna().all()
    return rows,{k:v for time in files for k,v in np.load(OUT/('shadow_270101_'+time+'.npz')).items()}
def sensor(e,data):
    k=str(e.event)
    idx,ray,spans=[data[k+x]for x in ['index','bits','spans']]
    start=idx[0] if len(idx)else 0
    last=idx[-1] if len(idx)else 0
    def build(m):
        z=np.zeros((last-start+1,2),np.uint8)
        z[idx-start]=np.bitwise_or.reduce(m,axis=1)
        return z
    ideal=build(np.isfinite(spans[...,0]))
    array=build(ray[...,0])
    left,right=build(ray[...,1]),build(ray[...,2])
    x=np.arange(-6,7,2)
    deep=((x>=spans[...,0,None]+.5)&(x<=spans[...,1,None]-.5))@(1<<np.arange(7))
    # In a stress replay, hide the second body by time, not by its input ID.
    hidden=ray[...,0].copy()
    if e.lower>1:
        first=np.where(np.isfinite(spans[...,0,0]).any(axis=1))[0][0]
        one=np.flatnonzero(np.isfinite(spans[first,:,0,0]))[0]
        hidden[:,np.arange(hidden.shape[1])!=one]=0
    yield 'ideal',int(start),ideal
    yield 'center',int(start),array&8
    yield 'array',int(start),array
    if not e.lower:return
    for key,mask in [('shift_left',left),('shift_right',right),('blind_center',array&119),
       ('blind_pair',array&103),('left_half',array&15),('grazing',build(deep)),('transparent',array*0),
       ('inverted',array[:,::-1]),('dropout',array),('self_test',array),('stuck_dark',array|8)]:
        yield key,int(start),mask
    if e.lower>1:yield 'hidden_body',int(start),build(hidden)
    dilated=np.zeros((array.shape[0]+12,2),dtype=np.uint8)
    for step in range(13):dilated[step:step+len(array)]|=array
    yield 'stretch_3ms',int(start),dilated
    yield 'early',max(0,int(e.turn*40-200)),array
    yield 'late',int(e.frames-8),array[:8]
    flicker=array.copy()
    j=len(flicker)//2;flicker[j:j+4]=0
    yield 'flicker',int(start),flicker
def run(rows,signals):
    fit=rows.query('group=="setting"')
    assert len(fit)==111 and not set(fit['case'])&{1984,8178}
    # Empirical upper envelope based on reference pulses of other models only.
    cap=int(max(fit.full_span_ms)*4)
    for e in rows.itertuples(index=False):
        for scenario,start,m in sensor(e,signals):
            steps=PERIODS if scenario in NOMINAL else [2,4]
            masks=m.tolist()
            for dt in steps:
                for phase in range(dt):
                    a=Monitor(dt,cap,phase)
                    a.healthy=scenario!='self_test'
                    j=(phase-start)%dt
                    first=(start+j-phase)//dt
                    for offset,(top,bottom) in enumerate(masks[j::dt]):
                        valid=not(scenario=='dropout'and offset==1)
                        a.feed(first+offset,top,bottom,valid)
                    if scenario=='stuck_dark':a.healthy=False
                    verdict=a.verdict(e.turn*40,e.frames-1)
                    yield dict(event=e.event,case=e.case,group=e.group,seed=e.seed,truth=e.lower,scenario=scenario,ms=dt/4,
                       phase_ms=phase/4,**verdict)
def summary(a):
    keys=['scenario','ms','group','event']
    gates=['single_row','basic','timed','no_return','strict']
    per=a.groupby(keys)[gates].mean().reset_index()
    for g in gates:
        per[g+'_any']=per[g]>0;per[g+'_all']=per[g]==1
    snap=per.drop(columns='event').groupby(keys[:-1]).sum().reset_index()
    snap['n']=per.groupby(keys[:-1]).size().to_numpy()
    return per,snap
if __name__=='__main__':
    events,signals=read_data();print(events.groupby('group')['case'].agg(['count','nunique']))
    a=pd.DataFrame(run(events,signals));per,snap=summary(a)
    for name,frame in [('events',events),('by_phase',a),('per_event',per),('summary',snap)]:
        frame.to_csv(OUT/(name+'_270101_1507.csv.gz'),mode='x',index=False,float_format='%.8g')
    print(snap.query('scenario=="array" and ms in [0.25,.5,1,2,5,10] and group in ["double","other_model","prior_single"]').iloc[:,1:8].to_string(index=False))
