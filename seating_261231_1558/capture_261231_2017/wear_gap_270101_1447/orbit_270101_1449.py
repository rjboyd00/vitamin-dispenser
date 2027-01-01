"""Continuous-orbit clearance bounds for the actual compiled, convex Center collision surfaces."""
from pathlib import Path
from collections import defaultdict
import json,csv,sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.optimize import minimize_scalar
from trimesh.triangles import closest_point
D=Path(__file__).resolve().parent
TAG='270101_1449'
BETA=np.deg2rad(115.)
SIN=np.array([0,2.7,1.25*np.sin(BETA)])
COS=np.array([0,0.,1.25*np.cos(BETA)])
DATA=json.loads((D/'center_270101_1448.json').read_text())
P=[np.array(r['points'])for r in DATA]
assert all(i==r['id']for i,r in enumerate(DATA))
RAILS={s:[i for i,r in enumerate(DATA)if r['move']==s]for s in ('ly','ry')}
FIXED={i for i,r in enumerate(DATA)if r['move']=='fixed'}
GROUPS={'outer guide':[79,80],'rear flank':[93,94],'rear pier':[96],'rear jamb':[100,104],
        'rear sill':[95],'rear hood incline':[102,106],'rear hood level':[103,107],
        'rear end':[97],'rear shroud sides':[101,105],'rear bottom':[98],'rear top':[99],
        'center spine':[113],'front spine':[108],'bridge fingers':[109,110],
        'lip floor':[21],'lip sides':[22,23],'bottom bed':[78,91],
        'fixed wings':[114,115],'lower catch':[111,112],'inlet frame':[19],
        'outer supports':[76,77],'feed cover':[81,82,83],'bottle':list(range(17))}
GROUPS['other fixed']=sorted(FIXED-set(sum(GROUPS.values(),[])))
assert sorted(sum(GROUPS.values(),[]))==sorted(FIXED)

def write(name,rows):
    if '--save'not in sys.argv:return
    with (D/f'{name}_{TAG}.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def motion(sign):return np.array([SIN,COS])*sign
def displacement(phase):return np.array([np.sin(phase),np.cos(phase)])
def box_bound(i,j,A):
    # Distance between conservative axis-aligned envelopes over the relative path.
    extent=np.linalg.norm(A,axis=0)
    return np.linalg.norm(np.maximum.reduce([np.zeros(3),P[i].min(0)-P[j].max(0)-extent,
               P[j].min(0)-P[i].max(0)-extent]))
def text(x):return ' '.join(f'{u:.7f}'for u in x)

class Supports:
    def __init__(self,i,j,A):
        self.i,self.j,self.A=i,j,A
        # Q-P. The nearest point to the relative displacement gives the actual pair gap.
        self.v=(P[j][:,None,:]-P[i][None,:,:]).reshape(-1,3)
        h=ConvexHull(self.v)
        self.ids=h.simplices
        self.triangles=self.v[self.ids]
        # Any unit direction supplies a continuous lower bound, since phase is unrestricted.
        normals=-h.equations[:,:3]
        values=self.gap(normals)
        k=np.argmax(values)
        self.lb=values[k]
        self.n=normals[k]
        a,b=A@self.n
        self.phase=np.arctan2(a,b)
    def gap(self,axes):
        # min projection of Q - max projection of P - exact amplitude of relative travel.
        return (P[self.j]@axes.T).min(0)-(P[self.i]@axes.T).max(0)-np.linalg.norm(self.A@axes.T,axis=0)
    def nearest(self,r):
        shift=displacement(r)@self.A
        q=closest_point(self.triangles,np.broadcast_to(shift,(len(self.triangles),3)))
        delta=q-shift
        g=np.linalg.norm(delta,axis=1)
        k=g.argmin()
        return g[k],q[k],delta[k]/g[k],self.ids[k]
    def solve(self,side):
        assert self.lb>0,(self.i,self.j,self.lb)
        phase=self.phase
        high=self.nearest(phase)[0]
        if high-self.lb>2e-6:
            trial=np.linspace(0,2*np.pi,72,endpoint=False)
            vals=np.array([self.nearest(t)[0]for t in trial])
            t=trial[vals.argmin()]
            if vals.min()<high:phase,high=t,vals.min()
            if high-self.lb>2e-6:
                result=minimize_scalar(lambda r:self.nearest(r)[0],bounds=(t-.09,t+.09),method='bounded',options={'xatol':1e-9})
                if result.fun<high:phase=result.x
        high,point,n,indices=self.nearest(phase)
        low=max(self.lb,self.gap(n[None,:])[0])
        assert low<=high+1.e-6
        weights=np.linalg.lstsq(np.vstack([self.v[indices].T,np.ones(3)]),np.r_[point,1],rcond=None)[0]
        assert min(weights)>-1.e-4
        da=displacement(phase)@motion(side)
        db=da-displacement(phase)@self.A
        px=weights@P[self.i][indices%len(P[self.i])]+da
        qx=weights@P[self.j][indices//len(P[self.i])]+db
        assert abs(np.linalg.norm(qx-px)-high)<1.e-6
        return dict(rail=self.i,other=self.j,lower_mm=low,upper_mm=high,
            phase_left_deg=np.rad2deg(phase)%360,point_rail_xyz=text(px),point_other_xyz=text(qx),axis=text(n))

def inspect(side,label,bunch,jlist,antiphase=False):
    # Broad-phase pruning is valid even if the best point occurs at a phase never sampled.
    A=motion(side*(2 if antiphase else 1))
    pairs=sorted((box_bound(i,j,A),i,j)for i in bunch for j in jlist)
    bounds=[];best=None
    for a,i,j in pairs:
        if best is not None and a>=best['upper_mm']-1.e-7:
            bounds.append(a)
            break
        h=Supports(i,j,A)
        if best is not None and h.lb>=best['upper_mm']-1.e-7:
            bounds.append(h.lb)
            continue
        record=h.solve(side)
        bounds.append(record['lower_mm'])
        if best is None or record['upper_mm']<best['upper_mm']:best=record
    low=min(bounds)
    new=dict(side='left'if side==1 else 'right',interface=label,pairs=len(pairs),**best)
    new['lower_mm']=low
    return new

def run():
    rows=[]
    for side,name in [(1,'ly'),(-1,'ry')]:
        for label,bunch in GROUPS.items():
            rows.append(inspect(side,label,RAILS[name],bunch))
    rows.append(inspect(1,'opposite rail',RAILS['ly'],RAILS['ry'],True))
    for row in sorted(rows,key=lambda r:r['lower_mm']):
        print(row['side'],row['interface'],row['rail'],row['other'],*(round(row[k],6)for k in ['lower_mm','upper_mm','phase_left_deg']),row['axis'])
    assert min(r['lower_mm']for r in rows)>.19
    # The other moving solids are all separated axially. Rotation is around Y.
    last=max(P[i][:,1].max()for i in sum(RAILS.values(),[]))+2.7
    for move in ['drum','gl','gr']:
        d=min(P[i][:,1].min()for i,r in enumerate(DATA)if r['move']==move)-last
        print(move,'lower bound',d);assert d>1.32
    write('limits',rows)
if __name__=='__main__':run()
