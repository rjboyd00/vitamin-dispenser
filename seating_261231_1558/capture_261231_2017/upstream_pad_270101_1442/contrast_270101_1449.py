"""Matched seed and same-step contrasts for the two one-second screens."""
from pathlib import Path
import pandas as pd
import numpy as np
import math
OUT=Path(__file__).resolve().parent
def read(name):
    d=pd.read_csv(OUT/(name+'.csv'))
    assert (d.solver==0).all() and (d.record_s==1).all()
    assert d.up_wrench_delta.max()<1e-8
    d['pinch']=d.pinch_ms>=10
    d['wing_wedge']=d.pinch & (d.pinch_zone==1)
    d['rail_pinch']=d.pinch & (d.pinch_zone==2)
    d['warning']=d.peak_mm>.25
    d['neck']=d.neck_count>0
    d['neck_all']=d.neck_count==np.where(d.load=='solo',1,5)
    d['early_peak']=d.up_sum_s<.2
    if 'opening_mm' in d:
        d['ramp']=d.ramp_count>0
        d['lip']=d.lip_count>0
        d['multiple_lip']=d.lip_count>1
        d['low']=d.low_body_count>0
        d['slow']=d.stranded_count>0
        d['above']=d.above_count>0
    return d
names=('enriched_270101_1445','finer_270101_1445','challenge_270101_1445')
s=pd.concat(list(map(read,names)))
w=read('openings_270101_1446')
assert len(s)==574 and len(w)==261
cols=['seed','us']
ref=s.query('arm=="reference"').set_index(cols)
o=w.query('opening_mm==12').set_index(cols).loc[ref.index]
assert len(o)==82 and (o.digest==ref.digest).all()
print('Repeated 12 mm baseline positions match all',len(o),'eligible run hashes')
def paired_sign(a,b):
    m=a+b
    return min(1,2*sum(math.comb(m,i) for i in range(min(a,b)+1))/2**m)
def calc(rows,task,step):
    control='reference' if task=='surface' else 12.
    key='arm' if task=='surface' else 'opening_mm'
    b=rows[rows[key]==control].sort_values('seed').reset_index(drop=True)
    rng=np.random.default_rng(990075)
    ids=np.hstack([rng.choice(g.index,(4000,len(g)),replace=True)for _,g in b.groupby(['case','load'])])
    for treatment,g in rows.groupby(key):
        a=g.sort_values('seed').reset_index(drop=True)
        assert (a.seed==b.seed).all() and (a.pose==b.pose).all() and a.seed.is_unique
        d=dict(task=task,subset=step,arm=treatment,n=len(a))
        for f in 'neck neck_all arrived aligned pinch wing_wedge rail_pinch warning early_peak ramp lip multiple_lip low slow above'.split():
            if f not in a:continue
            d[f]=a[f].sum()
            if f in ['arrived','pinch','lip','aligned']:
                i,j=int((a[f]&~b[f]).sum()),int((b[f]&~a[f]).sum())
                d[f+'_added'],d[f+'_lost']=i,j
                d[f+'_p']=paired_sign(i,j)
        for f in 'up_sum_N pad_sum_N active_sum_N stair_sum_N wing_sum_N pair_sum_N other_sum_N pad_slip_mJ up_slip_mJ pad_compression_mJ pad_impulse_mNs up_approach_mm_s first_arrival_s'.split():
            x=a[f].to_numpy()
            delta=x-b[f].to_numpy()
            d[f]=np.nanmedian(x) if np.isfinite(x).any() else ''
            d[f+'_max']=a[f].max()
            d[f+'_p90']=a[f].quantile(.90)
            d[f+'_paired']=np.nanmedian(delta) if np.isfinite(delta).any() else ''
            if step=='main' and f in ['up_sum_N','pad_sum_N','pad_slip_mJ','active_sum_N']:
                d[f+'_lo'],d[f+'_hi']=np.quantile(np.median(delta[ids],axis=1),[.025,.975])
        yield d
def panels():
    for task,r in [('surface',s),('opening',w)]:
        m=r.query('offset==271000000')
        for step,a in [('main',m.query('us>60')),('same24',m.query('us>60 and rep<2')),('fine24',m.query('us<60 and rep<2')),('coarseCap',m.query('us>60 and case==3347')),('oldCoarse',r.query('offset==90000000 and us>60')),('oldFine',r.query('offset==90000000 and us<60'))]:
            yield from calc(a,task,step)
        if task=='opening':yield from calc(m.query('us<60 and case==3347'),task,'fineCap')
        for c,g in m.query('us>60').groupby('case'):yield from calc(g,task,'model_'+str(c))
        for c,g in m.query('us>60').groupby('family'):yield from calc(g,task,c)
        for c,g in m.query('us>60').groupby('load'):yield from calc(g,task,c)
out=pd.DataFrame(panels())
out.to_csv(OUT/'contrast_270101_1449.csv',index=False,float_format='%.7g',mode='x')
print(out.query('subset=="main"')[['arm','arrived','arrived_added','arrived_lost','up_sum_N','up_sum_N_paired','up_sum_N_lo','up_sum_N_hi','pad_slip_mJ','pinch','warning','early_peak','lip','multiple_lip','slow']].round(3).to_string(index=False))
