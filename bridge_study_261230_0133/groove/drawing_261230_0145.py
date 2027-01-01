"""Two orthographic projections of the same first dwell poses. No illustrative body placement."""
from pathlib import Path
from datetime import datetime
import os, json, csv
HERE=Path(__file__).resolve().parent
os.environ['MPLBACKEND']='Agg'
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.spatial import ConvexHull
import matplotlib.pyplot as plt

ink='#142f45'
muted='#496477'
wall='#dce5e9'
drum='#b6c8d0'
teal='#00796e'
rust='#b6401d'
names={'track':'Track', 'V':'V taper', 'U':'Deep U'}
data=json.loads(next(HERE.glob('sections_*.json')).read_text())
with (HERE/'groove_cycles_261230_0142.csv').open() as f:
    follow={r['groove']:r for r in csv.DictReader(f) if r['pill']=='size00' and r['seed']=='7101' and r['turn']=='2'}
fig=plt.figure(figsize=(12,10.5),facecolor='#fbfcfc')
fig.text(.045,.953,'What waits above a loaded pocket?',fontsize=23,weight='bold',color=ink)
fig.text(.045,.915,'Same size 00 pack at the first loading pause. Each chute dispensed one capsule on the first turn.',fontsize=13,color=muted)
fig.text(.045,.875,'●  Within 15° of the shaft',fontsize=12,color=teal,weight='bold')
fig.text(.31,.875,'●  More than 15° off axis',fontsize=12,color=rust,weight='bold')
fig.text(.60,.875,'Height marks are millimeters above the axle.',fontsize=11,color=muted)
for i,(key,name) in enumerate(names.items()):
    cfg=data[key]['config']
    bodies=data[key]['bodies']
    x0=.081+.302*i
    center=x0+.135
    fig.text(center,.826,name,fontsize=16,color=ink,weight='bold',ha='center')
    fig.text(center,.802,f"Taper begins at {cfg['right'][1][1]} mm",fontsize=11,color=muted,ha='center')
    for side,y0 in enumerate([.474,.124]):
        ax=fig.add_axes([x0,y0,.27,.307])
        ax.set_facecolor('white')
        ax.set_aspect('equal')
        ax.set_xlim(-18,18)
        ax.set_ylim(10,54)
        ax.set_xticks([])
        ax.set_yticks([15,22,30,37,44,52])
        ax.tick_params(length=0,pad=5,colors=muted,labelsize=9)
        for s in ax.spines.values():s.set_visible(False)
        if i==0:
            ax.set_ylabel(['Along shaft  ·  X and Z', 'Side view  ·  Y and Z'][side],fontsize=12,
                          color=ink,weight='bold',labelpad=10)
        for sign in (-1,1):
            if not side:
                w=cfg['right'][0][0]
                z0=np.sqrt(22.5**2-w*w)
                z=np.linspace(10,z0,50)
                z,x=np.r_[z,cfg['right'][1][1],52,52,54],np.r_[np.sqrt(22.5**2-z*z),w,16,14,14]
            else:
                w=cfg['lane']/2
                z,x=np.array([10,22.6,22.6,28,50,52,52,54]),np.array([15.2,15.2,w,w,15.2,15.2,11.9,11.9])
            ax.fill_betweenx(z,sign*x,sign*19,color=wall)
            ax.plot(sign*x,z,color='#718a98',lw=1.3)
        if side:
            w=cfg['span']/2
            x=[-14.8,-14.8,-w,-w,w,w,14.8,14.8]
            z=[10,22,22,cfg['seat'],cfg['seat'],22,22,10]
        else:
            (_, _),(a,b),(g,h),_=cfg['flanks'][1]
            slope=(g-a)/(h-b)
            intercept=a-slope*b
            zmax=(-slope*intercept+np.sqrt((1+slope*slope)*484-intercept**2))/(1+slope*slope)
            u=np.linspace(10,zmax,50)
            v=np.sqrt(484-u*u)
            x=np.r_[-v,np.array(cfg['cut'])[1:-1,0],v[::-1]]
            z=np.r_[u,np.array(cfg['cut'])[1:-1,1],u[::-1]]
        ax.fill(x,z,fc=drum,ec=muted,lw=1.3)
        for body in reversed(bodies):
            p=np.array(body['points'])[:,[side,2]]
            hull=p[ConvexHull(p).vertices]
            color=teal if body['angle']<=15 else rust
            ax.fill(*hull.T,fc=color,alpha=.22)
            ax.plot(*np.vstack([hull,hull[0]]).T,color=color,lw=1.8)
    r=follow[key]
    success=r['status']=='complete' and r['drops']=='1' and int(r['pinch_ms'])<10
    fig.text(center,.086,'Turn two  ·  '+('one exit' if success else r['status']),ha='center',
             color=teal if success else rust,fontsize=12,weight='bold')
fig.text(.045,.034,'One matched example, seed 7101. Capsule outlines are projections and can overlap in a view. Walls show the central section.',
         color=muted,fontsize=10.5)
out=HERE/('groove_views_'+datetime.now().strftime('%y%m%d_%H%M')+'.png')
assert not out.exists()
fig.savefig(out,dpi=150)
print(out)
