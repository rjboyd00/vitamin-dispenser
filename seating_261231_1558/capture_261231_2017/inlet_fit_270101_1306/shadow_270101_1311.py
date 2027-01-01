"""Through-beam projection under centered flat loading. A 0.25 margin covers 0.15 radius + 0.10 placement."""
from entrance_270101_1310 import Catalog,groups,FAMILIES,np,csv,HERE,ConvexHull,intersect_band
from itertools import product
from math import isfinite
grid=np.array([-10.,-6.75,-4.45])
def beam_margin(projected):
    q=ConvexHull(projected).equations
    return -np.max(q[:,0,None]*grid+q[:,1,None]*25.90+q[:,2,None],0)
def model(v,face):
    v=v[:,[0,2,1]]*[1,1,-1]
    v-=(v.min(0)+v.max(0))*.5
    y0=-12.375-np.min(v[:,1])
    y1=face-np.max(v[:,1])
    assert y1>y0
    mid=.5*(y1+y0)
    yy=np.unique(np.r_[np.arange(y0,y1,.10),y0,mid,y1])
    jaws=[np.array([[s*x,y,z]for x in [1.65,36]for y in [-12,12]for z in [22.85,24.]])for s in [-1,1]]
    vals=[]
    for ly,lz in product([-1,1],repeat=2):
        pv=v*[ly*lz,ly,lz]
        bottom=24.-pv[:,2].min()
        required=np.maximum.reduce([intersect_band(b,pv,yy)[1]for b in jaws])
        assert np.all(np.isfinite(required)) and max(required)<bottom+1.e-4
        for mode in ('datum','contact'):
            zz=required if mode=='contact'else np.repeat(bottom,len(yy))
            q=ConvexHull(pv[:,1:]).equations
            signed=-np.max(q[:,0,None,None]*(grid[None,None,:]-yy[None,:,None])+q[:,1,None,None]*(25.90-zz[None,:,None])+q[:,2,None,None],0)
            for k,y in enumerate(yy):
                pos='start'if y==y0 else 'center'if y==mid else 'end' if y==y1 else 'transit'
                vals.append(dict(mode=mode,orient_y=ly,orient_z=lz,y=y,pos=pos,sink=bottom-zz[k],near=signed[k,0],
                                 mid=signed[k,1],late=signed[k,2],two=max(signed[k,1:])))
    return vals
def run():
    lib=Catalog();audit=[]
    for group,members in groups():
        for family,ids in members.items():
            target,L,T=FAMILIES[family]
            face=L+1.2-12.375
            for i in ids:
                tests=model(lib.vertices(i).astype(float),face)
                for mode in ['datum','contact']:
                    for loc in ['center','end','start','range']:
                        selection=[r for r in tests if r['mode']==mode and (loc=='range'or r['pos']==loc)]
                        worst={k:min(r[k]for r in selection)for k in ('near','mid','late','two')}
                        audit.append(dict(group=group,family=family,case=i,mode=mode,position=loc,
                                          sink_max=max(r['sink']for r in selection),**worst))
    with (HERE/'shadow_270101_1311.csv').open('x')as f:
        writer=csv.DictWriter(f,fieldnames=list(audit[0]));writer.writeheader();writer.writerows(audit)
    for mode in ['datum','contact']:
        for loc in ['center','end','start','range']:
            sub=[r for r in audit if r['mode']==mode and r['position']==loc and r['group']!='template']
            print(mode,loc,'sink',round(max(r['sink_max']for r in sub),4),'n',len(sub))
            for k in ('near','mid','late','two'):
                p=[r[k]for r in sub]
                print(k,'zero',sum(v>=0 for v in p),' .25',sum(v>=.25 for v in p),'min',round(min(p),4))
if __name__=='__main__':run()
