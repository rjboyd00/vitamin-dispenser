"""Static kinematic counterexamples and optical sensitivity. Uses real catalog hulls."""
from pathlib import Path
import ast,json,csv,sys
import numpy as np
from scipy.spatial import ConvexHull
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'library'))
from catalog_261231_1610 import Catalog

FAMILIES={'Round':(2074,9.,3.60),'Long':(9013,15.,4.40),'Narrow':(7962,14.28,4.66)}
def groups():
    yield 'template',{name:[i]for name,(i,_,_)in FAMILIES.items()}
    for panel in ['shared_270101_1256','holdout_270101_1300']:
        with (HERE.parent/'clutch_270101_1243'/f'{panel}.log').open()as f:
            yield panel.split('_')[0],ast.literal_eval(f.readline())

def detect(v,y,z):
    eq=ConvexHull(v[:,1:]).equations
    # Positive inscribed margin suffices for full disk blockage in transverse projection.
    return float(-np.max(eq[:,0]*y+eq[:,1]*z+eq[:,2]))

def intersect_band(obstacle,pill,cy):
    pts=(obstacle[:,None,:]-pill[None,:,:]).reshape(-1,3)
    planes=ConvexHull(pts).equations
    ux,uy,uz,b=planes.T
    r=-b[:,None]-uy[:,None]*cy
    lo=np.max(r[uz<-1e-8]/uz[uz<-1e-8,None],0)
    hi=np.min(r[uz>1e-8]/uz[uz>1e-8,None],0)
    valid=(lo<hi-1e-8)&(np.min(r[abs(uz)<=1e-8],axis=0,initial=10)>-1e-9)
    return np.where(valid,lo,np.inf),np.where(valid,hi,-np.inf)

def bank(s,opened):
    return np.array([[s*x,y,z]for y,c,f in [(-21.675,1.8,27.2),(-12.675,4.875 if opened else 1.8,24)]
                    for x,z in ((c,f),(16.,f),(16.,f+1.2*(16-c)))])
def prism(a,b,z):
    return np.array([[x,y,w]for y,w0 in zip((a,b),z)for x in (-16,16)for w in (23,w0)])
def window(v,y,face,clearance):
    # Swept rigid hull has fixed yaw, roll, and pitch, centered at X=0. Height free.
    # Compare upper envelopes of supporting surfaces to lower face of each hood.
    static=prism(-21.675,-12.675,(27.2,24))
    bed=np.array([[s*x,u,z]for s in (-1,1)for x in (1.65,36)for u in (-12,12)for z in (22.85,24)])
    existing=intersect_band(static,v,y)[1]
    floors={w:np.maximum.reduce([existing,*[intersect_band(bank(s,w),v,y)[1]for s in (-1,1)]]) for w in (False,True)}
    out={}
    # Add separate fork sides. The earlier ramp end and moving stair fingers are excluded.
    base=np.maximum(*[intersect_band(bed[s:s+8],v,y)[1]for s in (0,8)])
    for edge in [-12.35,-9,-6]:
        top=np.array([[x,u,z]for x in (-4.5,4.5)for u in (edge,face)for z in (clearance,clearance+2.)])
        ceiling=intersect_band(top,v,y)[0]
        for w,f in floors.items():
            gap=ceiling-np.maximum(base,f)
            out[('wide'if w else 'stock')+'_'+str(abs(edge))]=float(np.min(gap))
    return out

def check():
    lib=Catalog()
    result=[]
    for panel,group in groups():
        for fam,ids in group.items():
            target,L,T=FAMILIES[fam]
            face=L+1.2-12.375
            for i in ids:
                a=lib.vertices(i).astype(float)
                x,t,l=a.T
                p=np.column_stack((x,l,-t))
                p-=(p.max(0)+p.min(0))*.5
                W,D,H=np.ptp(p,0)
                located=face-D/2
                v=p+[0,located,24.+H/2]
                row=dict(panel=panel,family=fam,case=i,shape=lib.rows[i]['shape'],width=W,length=D,thickness=H,
                         static_headroom=T+.95-H,reach_at_stop=located-D/2+12.375)
                for pos,y in [('near',-10.),('mid',-6.75)]:
                    row[pos+'_end']=detect(v,y,25.90)
                    row[pos+'_center']=detect(v-[0,row['reach_at_stop']/2,0],y,25.90)
                # Margins at 0.1 mm Y intervals. A negative is a static obstruction witness,
                # not a proof of jamming with free pitch or rotated poses.
                y=np.arange(-12.35-D/2+.01,located+.005,.1)
                row.update(window(p,y,face,24.+.95+T))
                result.append(row)
    return result
if __name__=='__main__':
    rows=check()
    with (HERE/'entrance_270101_1310.csv').open('x')as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    for row in rows[:3]:print(row)
    for panel in ['shared','holdout']:
        sub=[r for r in rows if r['panel']==panel]
        for key in ('near_end','mid_end','near_center','mid_center','stock_12.35','wide_12.35','wide_9','wide_6'):
            values=[r[key]for r in sub];print(panel,key,'nonnegative',sum(x>=0 for x in values),'min',min(values))
