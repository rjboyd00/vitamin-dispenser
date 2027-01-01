"""Archive-matched motion with per-ray intersections. Run serially via the MuJoCo interpreter."""
import sys,json,csv,gzip,ctypes as ct
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
B=D.parent/'double_stop_270101_1503'
sys.path.insert(0,str(B))
import loading_270101_1512 as c
rs=[r for r in csv.DictReader(gzip.open(B/'wing_270101_1512.csv.gz','rt'))if r['arm']=='sweepV75'and r['load']=='solo']
class Capture(c.Motion):
    def solver(self,m,d,n,steps,stride,*args):
        f=np.empty((steps+1,self.s.model.nq))
        x=list(args);old=x[-6];x[-6]=f.ctypes.data
        frames=super().solver(m,d,n,steps,1,*x)
        assert frames>0 and n==1
        self.full=f[:frames]
        a=np.ascontiguousarray(self.full[::stride])
        ct.memmove(old,a.ctypes.data,a.nbytes)
        ct.cast(x[-5],ct.POINTER(ct.c_double))[9+2*n]=len(a)
        return len(a)
    def trial(self):
        r=super().trial()
        Capture.last=self
        return r
def bitmask(rays):
    return ''.join(s if x>=0 else '-' for s,x in zip('LCR',rays))
def record(i,rep):
    r,=[t for t in rs if int(t['case'])==i and int(t['rep'])==rep]
    job=(i,r['load'],rep,float(r['us']),1)
    out,=c.compare(job,[c.immediate],438000000,impl=Capture)
    assert set(r)==set(out)
    assert not [k for k,v in out.items()if r[k]!=('' if v is None else str(v))]
    tr=Capture.last;s=tr.s;m=s.model;d=s.data
    q,st,ev,report=tr.arrays
    steps=round(.001/s.dt);q1=tr.full[::steps];assert np.array_equal(q1[::10],q)
    pose=[];contact=[];rays=[]
    origin=np.array([[3.5*j+float(r['dx']),-15.1,(22.35 if j else 22.65)+float(r['dz'])]for j in (-1,0,1)])
    pill=int(m.body_geomadr[7])
    parts=[]
    for j in range(m.ngeom):
        b=int(m.geom_bodyid[j])
        if b>=2 or j in (21,22,23,108,109,110):
            parts.append(dict(j=j,b=b,m=int(m.geom_dataid[j]),xyz=c.mesh(m,j).tolist()))
    for k,f in enumerate(q1):
        d.qpos[:]=f;c.mj.mj_kinematics(m,d)
        pose.append(np.column_stack((d.xpos,d.xquat)))
        d.qpos[:]=tr.full[max(0,k*steps-1)];c.mj.mj_forward(m,d)
        intersections=[]
        for p in origin:
            v=c.mj.mj_rayMesh(m,d,pill,p,np.array([0.,1.,0.]),None)
            intersections.append(v if 0<=v<30.2 else -1)
        rays.append(intersections)
        if k>0 and k%10==0:
            assert bool(ev[k//10,0])==bool(max(intersections)>=0),(i,k,intersections,ev[k//10])
        contact.append(sorted(set(int(z.geom[j]) for z in d.contact if z.dist<0 for j in [0,1] if z.geom[1-j]==pill)))
    a,b,cc,dd=q1[:,-4:].T
    tilt=np.rad2deg(np.arccos(np.clip(abs(2*(a*b+cc*dd)),0,1)))
    pitch=np.rad2deg(np.arcsin(np.clip(abs(1-2*(b*b+cc*cc)),0,1)))
    zmax=np.empty(len(q1));rad=np.empty(len(q1))
    for k,f in enumerate(q1):
        v=s.vs[0]@c.rotation(f[-4:]).T+f[-7:-4]
        zmax[k]=v[:,2].max();rad[k]=np.hypot(v[:,0],v[:,2]).max()
    checks=np.flatnonzero(ev[:,5])
    timeline=[(int(r['seen'])*10)]+(checks*10).tolist()
    print(i,rep,len(r),np.round(np.ptp(s.vs[0],axis=0),2),'delay',r['delay'],'turn',r['turn'],'w',r['overlap_flag'])
    for k in timeline:
        if k<0:continue
        tick=k//10-int(r['delay'])
        print(k,','.join(bitmask(rays[f*10])for f in range(tick-2,tick+1)), 'b/j', ''.join(str(int(v))for v in ev[tick-2:tick+1,2]),''.join(str(int(v))for v in ev[tick-2:tick+1,4]),'gap',round(10.1-2*q1[k,5],2),'xyz',np.round(q1[k,-7:-4],2),'tilt',round(tilt[k],1),'pitch',round(pitch[k],1),'zmax',round(zmax[k],2),'rad',round(rad[k],2),'contacts',contact[k])
    with (D/f'run_{i}_{rep}_270101_1532.npz').open('xb')as f:
        np.savez_compressed(f,pose=pose,q=q1[:,:7],signals=ev,parts=json.dumps(parts),contacts=json.dumps(contact),meta=json.dumps(r),rays=rays,origin=origin,tilt=tilt,pitch=pitch,zmax=zmax,radius=rad,dimensions=np.ptp(s.vs[0],axis=0))
if __name__=='__main__':
 for a in sys.argv[1:]:record(*map(int,a.split('-')))
