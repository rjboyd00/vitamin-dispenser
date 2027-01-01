"""Extract certified inscribed ellipsoids from the archived triangular faces."""
from inspect_261231_1654 import *
import ctypes as ct
import time
ROOT=Path(__file__).resolve().parent
dll=ct.CDLL(str(ROOT/'rotations_261231_1656.dylib'))
test=dll.check
test.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p];test.restype=None
def check(e,b,steps=2400,depth=21):
 e,b=[np.ascontiguousarray(a,dtype='d') for a in np.broadcast_arrays(e,b)]
 assert e.shape[-1]==3 and np.all(e>0) and (e[...,0]>=e[...,1]).all() and (e[...,1]>=e[...,2]).all()
 out=np.zeros(e.shape[:-1],dtype=np.int32)
 test(out.size,e.ctypes.data,b.ctypes.data,steps,depth,out.ctypes.data)
 return out
def shape_data():
 out=[]
 for i,r in enumerate(lib.rows):
  spans,n,v=prep(i)
  # Optimize among concentric axial ellipsoids by sampling a free thickness ratio.
  horiz=(n[:,:2]**2).sum(1);vertical=n[:,2]**2
  iso=1/np.sqrt((horiz+vertical).max())
  ratio=np.r_[iso,np.arange(.85,1,.005),.9999]
  free=np.sqrt(np.maximum(0,1-vertical[:,None]*ratio**2)/np.maximum(1e-15,horiz[:,None])).min(0)
  free[0]=iso
  k=np.argmax(free**2*ratio)
  radi=np.array([free[k],free[k],ratio[k]])*.999999
  radi*=min(1,.999999/np.linalg.norm(n*radi,axis=1).max())
  assert np.linalg.norm(n*radi,axis=1).max()<.9999999
  out.append([*spans,*radi])
 return np.array(out)
def sorted_dims(d):
 return np.sort(d,axis=-1)[...,::-1].copy()
if __name__=='__main__':
 a=shape_data(); np.save('cores_261231_1657.npy',a)
 d=sorted_dims(a[:,:3])
 e=sorted_dims(a[:,:3]*a[:,3:])
 sh=np.array([r['shape'] for r in lib.rows])
 for extra in [.5,.75,1.]:
  start=time.time()
  rc=check(e,d+extra,10000,24)
  print(extra,'failures',sum(rc<0),[(g,int(sum(rc[sh==g]<0))) for g in np.unique(sh) if (rc[sh==g]<0).any()], 'seconds',round(time.time()-start,3))
 for factor in [1.25,1.35,1.45,1.55]:
  start=time.time();rc=check(e,d*factor)
  print(factor,round(time.time()-start,3),np.percentile(rc,[0,25,50,75,95,100]),(rc>0).sum())
