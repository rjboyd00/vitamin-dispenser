"""Replay the exact 801 error streams on controlled blocked and fully closed fixtures."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import brentq
D=Path(__file__).resolve().parent
t=pd.read_csv(D.parent/'double_stop_270101_1503'/'wing_270101_1512.csv.gz',low_memory=False).query('arm=="sweepV75"').copy()
q=pd.read_csv(D.parent/'clearance_270101_1532'/'veto_270101_1532.csv.gz')
assert len(t)==801 and t.seed.is_unique and set(t.seed)==set(q.seed)
def reconstruct(r):
    p=np.random.default_rng(8201001+r.seed)
    bias=p.normal(size=2)*.045
    xy=p.normal(size=2)*[.08,.06]
    delay=int(p.integers(0,3))
    seq=bias+p.normal(size=(401,2))*.015
    faults=np.zeros((401,2))
    for j in (0,1):
        hit=np.flatnonzero(p.random(400)<.001)
        for h,sign in zip(hit,p.choice([-1,1],len(hit))):faults[h:h+2,j]=sign
    u=np.random.default_rng(913093+r.seed)
    cal=(bias+u.normal(size=(12,2))*.015).mean(axis=0)+u.normal(size=2)*.010
    assert np.allclose([*bias,*xy,*cal],[r.left_bias,r.right_bias,r.dx,r.dz,r.cal_l,r.cal_r],atol=1e-12)
    assert delay==r.delay
    h=r.first
    idx=np.r_[np.arange(h-delay-2,h-delay+1),h]
    return seq[idx],cal,faults[idx,1]
def intensity(stroke,edge=32.65,r=.15):
    u=np.clip((edge-36+stroke)/r,-1.,1.)
    return .5+(np.arcsin(u)+u*np.sqrt(1-u**2))/np.pi
def station():
    err,cal,fault=map(np.stack,zip(*(reconstruct(r)for r in t.itertuples(index=False))))
    mm=err-cal[:,None,:]
    rows=[]
    for weak in (3.20,3.25,3.28,3.29,3.30,3.31,3.32,3.33,3.34,3.35,3.36,3.37,3.38,3.39,3.4):
        for strong in (weak,3.4)if weak!=3.4 else (3.4,):
            truth=weak>3.30
            for name,e in [('uncalibrated',err),('current',mm),('positive_drift',mm+[.05,0]),('negative_drift',mm-[.05,0]),('left_stuck',mm+[10.,0])]:
                pos=e+[weak,strong]
                scan=(pos>3.30).all(axis=2)
                sw=np.where(fault>0,True,np.where(fault<0,False,scan))
                allow=sw.all(axis=1)
                # A distinct optical branch. Use adverse bounded errors, per side, on every reading.
                plus=intensity(weak+.015)+.05
                minus=intensity(weak-.015)-.05
                rows.append(dict(sensor=name,left=weak,right=strong,travel_ok=truth,replays=len(allow),
                    three=sw[:,:3].all(axis=1).sum(),authorized=allow.sum(),wrong=(allow!=truth).sum(),
                    optical_best=plus>.50,optical_worst=minus>.50,optical_min=minus,optical_max=plus,
                    fused_best=int(allow.sum())if plus>.50 else 0,fused_worst=int(allow.sum())if minus>.50 else 0))
    a=pd.DataFrame(rows)
    a.to_csv(D/'risk_270101_1537.csv',mode='x',index=False)
    print(a.query('sensor=="current" and right==3.40')[['left','three','authorized','wrong','optical_min','optical_max']].round(4).to_string(index=False))
    print(a.query('left==3.29 and right==3.4')[['sensor','authorized']])
    return brentq(lambda x:intensity(3.35+x)-.55,0,.15)
def optics():
    x=t.dx.to_numpy();z=t.dz.to_numpy()
    paths=[(0,22.65),(-3.50,22.35),(3.50,22.35)]
    out=t[['case','load','rep','seed','turn','dx','dz']].copy()
    for m,n in zip(('center','left','right'),paths):
        a=x+n[0];b=z+n[1]
        out[m+'_drum']=np.hypot(a,b)-22.-.295-.15
        out[m+'_jaw']=np.hypot(np.maximum(1.65-abs(a),0),22.85-b)-.15
    out['port']=.50-.15-np.hypot(x,z)
    out['rotor']=out.filter(regex='_drum$').min(axis=1)
    out['jaw']=out.filter(regex='_jaw$').min(axis=1)
    out['minimum']=out[['port','rotor','jaw']].min(axis=1)
    out.to_csv(D/'optics_270101_1537.csv',mode='x',index=False)
    print(out[['port','rotor','jaw','minimum']].min())
    for delta in [0,.025,.05,.10]:
        print(delta,(out[['port','rotor','jaw','minimum']]<=delta).sum().to_dict(),(out.query('turn>=0').minimum<=delta).sum())
    print(out.nsmallest(2,'minimum').to_string(index=False))
def actual(error):
    q['estimated_min']=(10.1-q.sample_gap)/2
    q['switch_ideal']=q.estimated_min>3.3
    q['wrong']=q.jaw==q.switch_ideal
    q['worst_light']=intensity(q.estimated_min-.015)-.05
    q['best_light']=intensity(q.estimated_min+.015)+.05
    q['clear']=q.worst_light>.5
    q['deny']=q.best_light<=.5
    fields='seed case shape load rep pose h check last reason turn lower sample_gap jaw beam estimated_min wrong worst_light best_light clear deny'.split()
    q[fields].to_csv(D/'events_270101_1537.csv',mode='x',index=False)
    print(q.groupby('reason').agg({'estimated_min':'min','wrong':'sum','clear':'sum','deny':'sum'}))
    print('5% equiv mm',error,'min turn margin',q.query('reason=="turn"').estimated_min.min()-3.35-.015-error)
    print('at full',intensity(3.4),'at 3.30',intensity(3.3))
if __name__=='__main__':actual(station());optics()
