"""One additional recording per start at every solver step, on the same 62.5 microsecond integration grid."""
from pairs_270101_1503 import *
import ctypes as ct
class Fine(Trace):
    def solver(self,m,d,n,steps,stride,*args):
        q=np.empty((steps+1,self.s.model.nq))
        other=list(args)
        old=other[-6];other[-6]=q.ctypes.data
        frames=c.Monitor.solver(self,m,d,n,steps,1,*other)
        assert frames>0
        self.fine=q[:frames]
        self.full=self.fine[::4].copy()
        self.q=self.full[:,-7*n:].reshape(-1,n,7)
        a=np.ascontiguousarray(q[:frames:stride])
        ct.memmove(old,a.ctypes.data,a.nbytes)
        st=ct.cast(other[-5],ct.POINTER(ct.c_double));st[9+2*n]=len(a)
        return len(a)
def highrate(i):
    from pairs_270101_1503 import replay
    replay.__globals__['Trace']=Fine
    r=replay(i)
    v=np.load(D/f'trace_{i}_270101_1504.npz')
    err=np.abs(v['pose'][:,7:]-r.q).max();print('max normalized pose difference',err);assert err<1e-12
    assert np.array_equal(v['q'],r.full[:,:7])
    s=r.s;m=s.model;d=s.data
    ids=list(map(int,r.row['lower_ids'].split('|')))
    print('step',s.dt,'nq',r.fine.shape)
    for k in ids:
        p=r.fine[:,7+7*k:14+7*k]
        sub=np.flatnonzero(np.abs(p[:,2]+32)<s.radii[k]+.0001)
        a,b,c1,d1=p[sub,3:].T
        rot=np.column_stack((2*(b*d1-a*c1),2*(c1*d1+a*b),1-2*(b*b+c1*c1)))
        z=p[sub,2,None]+rot@s.vs[k].T
        ix=sub[(z.min(1)<=-32)&(z.max(1)>=-32)]
        assert np.all(np.diff(ix)==1)
        print('body',k,'plane on,off',ix[0]/16,(ix[-1]+1)/16,'first inlet',np.flatnonzero(p[:,1]>=-12.375)[0]/16,'first in',np.flatnonzero((p[:,1]>=-12.375)&(p[:,2]<22))[0]/16)
    a=np.flatnonzero(r.arrays[2][:int(r.row['turn'])+1,5])
    for h in a:
        delta=int(r.row['delay'])
        for index in range(h-delta-2,h-delta+1):
            # The forward kinematics seen by the observer precede the recorded pose by one step.
            d.qpos[:]=r.fine[160*index-1]
            c.mj.mj_forward(m,d)
            hit=[]
            for k in range(s.n):
                for side in (-1,0,1):
                    p=np.array([3.5*side+float(r.row['dx']),-15.1,(22.35 if side else 22.65)+float(r.row['dz'])])
                    g=int(m.body_geomadr[7+k])
                    dist=c.mj.mj_rayMesh(m,d,g,p,np.array([0.,1.,0.]),None)
                    if 0<=dist<30.2:hit.append((k,side))
            e=r.arrays[2][index]
            assert int(bool(hit))==int(e[0])
            print('check_ms',h*10,'sensor_ms',index*10,'blocked_body_ray',hit,'beam,jaws',int(e[2]),int(e[4]))
if __name__=='__main__':
 for i in [8178,1984]:highrate(i)
