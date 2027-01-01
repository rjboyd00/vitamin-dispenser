"""Read the released STEP solids and the actual 8178 caplet. Cut through its axial center."""
import json
import numpy as np
import cadquery as cq
import trimesh
from pathlib import Path
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
B=D.parent/'double_stop_270101_1503'
solids=cq.importers.importStep(str(B/'assembly_saddle177_270101_1511.step')).solids().vals()
loose=cq.importers.importStep(str(B/'saddle177_270101_1511.step')).solids().val()
assert len(solids)==6 and all(b.isValid()for b in solids)
assert abs(loose.Volume()-solids[1].Volume())<1e-7 and loose.cut(solids[1]).Volume()<1e-6
parts=json.loads(str(np.load(D.parent/'double_replay_270101_1503'/'trace_8178_270101_1504.npz')['parts']))
v=np.array(next(x['xyz']for x in parts if x['b']==7))
assert np.allclose(np.ptp(v,0),[6.,3.1,13.])
v[:,0]-=.5*(max(v[:,0])+min(v[:,0]))
z=-v[:,1];z-=min(z)
needed=17.7+np.maximum(0,(abs(v[:,0])-1.5)*.65/1.885)-z
contacts=abs(needed-max(needed))<1.e-6
cy=-4.5475
world=np.column_stack([v[:,0],v[:,2]+cy,z+max(needed)])
spare=22.-max(np.hypot(world[:,0],world[:,2]))
assert spare>0
data={'cap':world,'spare':spare,'contacts':world[contacts]}
def cut(key,vertices,faces):
 tr=trimesh.Trimesh(vertices,faces,process=True)
 sec=tr.section([0,1,0],[0,cy,0])
 for n,e in enumerate(sec.entities):
  q=e.discrete(sec.vertices)
  data['slice_%s_%s'%(key,n)]=q[:,[0,2]]
  print(key,n,np.round(np.min(q,0),4),np.round(np.max(q,0),4))
cut('cap',world,ConvexHull(world).simplices)
for k in [0,1,3,4,5]:
 v,t=solids[k].tessellate(.005,.05)
 v=np.array([q.toTuple() for q in v]);t=np.array(t)
 data['v'+str(k)]=v;data['t'+str(k)]=t
 if k in (0,1):cut(k,v,t)
print('headroom',spare,'contact vertices',world[contacts])
with (D/'solids_270101_1518.npz').open('xb')as f:np.savez_compressed(f,**data)
