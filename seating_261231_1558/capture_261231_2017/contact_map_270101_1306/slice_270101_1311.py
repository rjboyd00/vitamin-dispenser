"""Export true convex meshes of a sustained distal pinch in the long insert."""
import json
from map_270101_1307 import *
from trace_270101_1212 import mesh,rotation
s=fixture(3635,'solo',2,62.5,Long);m=s.model;d=s.data
tr=Inspect(s,3635,'solo',2,62.5,1,90000000)
z=np.zeros((11,12));sensor.connect_trace(z.ctypes.data)
r=tr.inspect(debounce)
assert r['pose']=='3768aa1acc2fec74' and r['opposing_ms']==995.4
x,st,ev,report=tr.arrays
d.qpos[:]=x[-1];mj.mj_forward(m,d)
print(z[1]);print(x[-1],r['turn'])
items=[]
for j in range(m.ngeom):
    g=m.geom(j);b=int(g.bodyid[0])
    p=mesh(m,j)@rotation(d.xquat[b]).T+d.xpos[b]
    lo,hi=p.min(axis=0),p.max(axis=0)
    if lo[0]>12 or hi[0]<-12 or lo[2]>29 or hi[2]<10 or lo[1]>-3 or hi[1]<-5:continue
    print(j,naming(m,j),np.round(lo,2),np.round(hi,2))
    items.append(dict(id=j,name=naming(m,j),vertices=p.round(6).tolist()))
with open(ROOT/'slice_270101_1311.json','w') as out:json.dump(dict(pose=r['pose'],y=x[-1,-6],time=(len(x)-1)/100,items=items),out)
