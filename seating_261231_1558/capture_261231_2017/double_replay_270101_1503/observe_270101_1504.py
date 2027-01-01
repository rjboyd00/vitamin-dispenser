"""Screen both exits for timing, body extents, and nearby contacts. Sample spacing is 0.25 ms."""
from pairs_270101_1503 import *
import json
def inspect(i):
 tr=replay(i);s=tr.s;m=s.model;d=s.data
 shapes=[]
 for j in range(m.ngeom):
  g=m.geom(j);b=int(g.bodyid[0]);v=c.mesh(m,j)
  if b>=2 or j in (21,22,23,108,109,110):
   shapes.append(dict(j=j,b=b,name=g.name,xyz=v.tolist(),m=int(m.geom_dataid[j])))
   if i==8178 and (b>=4 or b==0):print(j,b,int(m.geom_dataid[j]),np.round(v.min(0),2),np.round(v.max(0),2))
 pose=[]
 for q in tr.full:
  d.qpos[:]=q;c.mj.mj_kinematics(m,d);pose.append(np.column_stack((d.xpos,d.xquat)))
 pose=np.array(pose);assert np.allclose(pose[:,7:],tr.q)
 r=tr.row; ids=[int(a)for a in r['lower_ids'].split('|')];turn=int(r['turn'])*40; rec={}
 print(i,'all min ticks',np.flatnonzero(np.diff((10.1-tr.full[:,5:7].sum(1)<3.5).astype(int))) /4+.25)
 tt=np.arange(len(pose))/4
 for k in ids:
  v=s.vs[k];R=np.array([c.rotation(o)for o in tr.q[:,k,3:]])
  q=tr.q[:,k,:3]
  def range_(a,b):return np.min(a,axis=b),np.max(a,axis=b)
  verts=q[:,None,:]+np.einsum('ijk,pk->ipj',R,v)
  rmax=np.hypot(verts[:,:,0],verts[:,:,2]).max(1)
  x0,x1=range_(verts[:,:,0],1);y0,y1=range_(verts[:,:,1],1);z0,z1=range_(verts[:,:,2],1)
  curtain=(z0<=-32)&(z1>=-32)
  assert np.any(curtain)
  which=np.flatnonzero(curtain)
  print('id',k,'occ',tt[which[0]],tt[which[-1]+1])
  print('at turn',np.round(q[turn],3),'min',np.round(verts[turn].min(0),4),'max',np.round(verts[turn].max(0),4),'radius',rmax[turn])
  for h in [turn,turn+400,turn+800]:
   d.qpos[:]=tr.full[h];c.mj.mj_forward(m,d)
   print('contact',tt[h],[(t.geom.tolist(),round(t.dist,4))for t in d.contact if 7+k in m.geom_bodyid[t.geom]and t.dist<=0])
  mask=(q[:,1]>=-12.375)&(q[:,2]<22)
  for x in [y1>=-12.375,q[:,1]>=-12.375,y0>=-12.375, mask, mask&(z1<=22.0), mask&(rmax<=22)]:
   print('  ',(np.flatnonzero(np.diff(x[:turn+1].astype(int)))+1)[:8]/4,end=' ')
  print()
  tilt=np.rad2deg(np.arccos(np.clip(abs(R[:,2,1]),0,1)))
  print('tilt',[(t,round(tilt[t*4],1))for t in [440,810,950,1100,1200,1410,1480,1530,1570,1800,2000]if t*4<=turn])
  rec[k]=dict(gate=tt[which[0]],off=tt[which[-1]+1],pos=q[turn].tolist(),r=float(rmax[turn]),min=verts[turn].min(0).tolist(),max=verts[turn].max(0).tolist(),tilt=float(tilt[turn]))
 print('upper field',tr.arrays[2].shape,'samples',[(x,tr.arrays[2][x,:6])for x in [110,124,148,186,200]if x<=int(r['turn'])])
 with (D/f'trace_{i}_270101_1504.npz').open('xb')as f:np.savez_compressed(f,pose=pose,q=tr.full[:,:7],signals=tr.arrays[2],parts=json.dumps(shapes),rec=json.dumps(rec),meta=json.dumps(r))
if __name__=='__main__':
 for i in [8178,1984]:inspect(i)
