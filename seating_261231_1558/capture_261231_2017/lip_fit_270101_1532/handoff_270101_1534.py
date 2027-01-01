"""Exact projected support on the final lip and moving beveled jaw in an aligned cross-section.
No contact dynamics. Positions and geometry are in mm. All samples are independent constructions.
"""
from pathlib import Path
from datetime import datetime
import sys,csv,gzip,json
import numpy as np
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'inserts_261231_1653'))
from inspect_261231_1654 import lib
STAMP=datetime.now().strftime('%y%m%d_%H%M')
GAPS=[3.3,3.,2.9,2.8,2.7,2.6,2.4,2.2,2.,1.8,1.6,1.4,1.2,1.,.8,.6]
LIPS=[1.8,2.,2.1,2.15,2.25,2.4,2.6,2.95]
S=1.55/2.2

def table(name,rows):
    path=D/f'{name}_{STAMP}.csv'
    with path.open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
    print(path.name,len(rows),flush=True)

def panel():
    with gzip.open(D.parent/'double_stop_270101_1503'/'wing_270101_1512.csv.gz','rt')as f:
        rows=[z for z in csv.DictReader(f) if z['arm']=='sweepV75']
    ids=sorted({int(z['case'])for z in rows})
    assert len(ids)==89 and len(rows)==801
    return ids,rows

def specs():
    with (D.parent/'wear_gap_270101_1447'/'center_270101_1448.json').open()as f:
        geoms=json.load(f)
    v=lambda j:np.array(geoms[j]['points'])
    def extent(j):
        a=v(j)
        return np.stack((a.min(0),a.max(0)))
    for j,lo,hi in [(20,[-31,-15.2,22.6],[31,-12.675,24]),(21,[-16,-21.675,23],[16,-12.675,27.2]),
        (22,[-16,-21.675,24],[-1.8,-12.675,44.24]),(23,[1.8,-21.675,24],[16,-12.675,44.24]),
        (84,[-4.575,3.105,25.45],[4.575,12.375,37]),(156,[5.05,-12,22.85],[36,12,24.85])]:
        assert np.allclose(extent(j),[lo,hi],atol=1e-5,rtol=0)
    for j in (155,156):
        x,y,z=v(j).T
        assert np.allclose(np.unique(np.round(np.c_[abs(x),z],4),axis=0),
          [[5.05,22.85],[5.05,23.30],[7.25,24.85],[36.,22.85],[36.,24.85]])
    return geoms

def data(i):
    v=lib.vertices(i).astype(float)
    v-=(v.min(0)+v.max(0))/2
    return v

def central_ball(i):
    v=data(i); h=ConvexHull(v)
    n=h.equations[:,:3]; b=h.equations[:,3]
    return dict(case=i,shape=lib.rows[i]['shape'],length=np.ptp(v[:,2]),width=np.ptp(v[:,0]),
        thickness=np.ptp(v[:,1]),min_caliper=np.ptp(v@n.T,axis=0).min(),sphere_diameter=-2*b.max())

def segment_radius(q):
    d=np.roll(q,-1,axis=0)-q
    u=np.clip(-np.sum(q*d,axis=1)/np.sum(d*d,axis=1),0,1)
    return np.linalg.norm(q+d*u[:,None],axis=1).min()

class Section:
    def __init__(self,i,angle,offset,flip=1):
        v=data(i)
        c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        x,z,y=v.T
        x,z=(x*c-z*s)*flip+offset, x*s+z*c
        q=np.c_[x,z]
        self.q=q[ConvexHull(q).vertices]
        self.x,self.z=self.q.T
        self.dx,self.dz=(np.roll(self.q,-1,axis=0)-self.q).T
    def slice(self,x):
        u=np.divide(x-self.x,self.dx,where=abs(self.dx)>1e-12,out=np.full_like(self.dx,np.inf))
        m=(u>=-1e-8)&(u<=1+1e-8)
        return self.z[m]+u[m]*self.dz[m]
    def jaw(self,gap):
        a=gap/2
        d=abs(self.x)-a
        z=(23.3+np.minimum(2.2,d)*S-self.z)[d>=-1e-8].max(initial=-np.inf)
        for x in [-a-2.2,-a,a,a+2.2]:
            z=max(z,23.3+min(2.2,abs(x)-a)*S-self.slice(x).min(initial=np.inf))
        return z
    def lip(self,w):
        return np.max(24+1.2*np.maximum(abs(self.x)-w,0.)-self.z)
    def jaw_details(self,gap):
        z=self.jaw(gap)
        if not np.isfinite(z):return dict(drop=True,center='',bottom='',radius='',ray='')
        q=self.q+[0,z]
        hit=False
        for x,b in [(-3.5,22.35),(0.,22.65),(3.5,22.35)]:
            cut=self.slice(x)+z
            if len(cut) and cut.min()<=b<=cut.max():hit=True
        return dict(drop=False,center=z,bottom=q[:,1].min(),radius=segment_radius(q),ray=hit)

def main():
    ids,_=panel()
    specs()
    spheres=[central_ball(i)for i in ids]
    table('cores',spheres)
    records=[];lip_records=[]
    for i in ids:
        for angle in [0,15,30,45,60,75,90]:
            for offset in [0.,.3]:
                t=Section(i,angle,offset)
                levels=[t.lip(w)for w in LIPS]
                for gap in GAPS:
                    row=t.jaw_details(gap)
                    records.append(dict(case=i,angle=angle,offset=offset,gap=gap,**row))
                    if row['drop']:continue
                    lip_records.append((angle,offset,gap,row['center']-np.array(levels)))
    table('support',records)
    out=[];lips=[]
    for gap in GAPS:
        group=[z for z in records if z['gap']==gap]
        for angle in ['all',0,90]:
            a=[z for z in group if angle=='all'or z['angle']==angle]
            carried=[z for z in a if not z['drop']]
            centered=[z for z in carried if z['offset']==0.]
            out.append(dict(gap=gap,angle=angle,poses=len(a),pass_slit=len(a)-len(carried),
                retained_lower_ray=sum(z['ray']for z in carried),
                centered_lower_ray=sum(z['ray']for z in centered),
                rotor_conflict=sum(z['radius']<22 for z in carried),
                rotor_conflict_ecc=sum(z['radius']<22.295 for z in carried),
                carrier_min_radius=min(z['radius']for z in carried),
                center_ball_blocks=sum(z['sphere_diameter']>gap for z in spheres),
                blocks_with_extra_030=sum(z['sphere_diameter']>gap+.30 for z in spheres)))
        up=np.stack([x[-1]for x in lip_records if x[2]==gap])
        for j,w in enumerate(LIPS):
            lips.append(dict(gap=gap,lip_half=w,retained_poses=len(up),
                same_x_upstep=23.3+S*np.clip(w-gap/2,0,2.2)-24.,
                projected_max=up[:,j].max(),positive=sum(up[:,j]>1e-7),gt020=sum(up[:,j]>.2)))
    table('retention',out)
    table('steps',lips)
if __name__=='__main__':main()
