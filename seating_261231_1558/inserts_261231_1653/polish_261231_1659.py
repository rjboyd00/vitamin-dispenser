from columns_261231_1658 import *
from functools import lru_cache
surf=ct.CDLL(str(ROOT/'surface_261231_1658.dylib'))
polys=surf.poly
polys.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_void_p]
polys.restype=None
@lru_cache(maxsize=400)
def polyinput(i):
 # Reflect across axes 0 and 2. Bound the symmetric subset by scaling down the
 # vertices until every reflected copy is INSIDE every archived hull half-space.
 spans,n,v=prep(i)
 # Replacing the vertex supports with the smaller hull keeps allowed translation bounds conservative.
 # Containment of the box center is checked using ALL reflected original face planes.
 vertices=np.ascontiguousarray(v*spans/2)
 planes=np.ascontiguousarray(n*2/spans)
 signs=np.array(list(product([-1.,1.],[1.],[-1.,1.])))
 p=(planes[:,None,:]*signs).reshape(-1,3)
 # Round planes to a common representative and add the maximum possible dot product error
 # to the threshold. All possible local point offsets are under 80 mm per axis.
 p=np.unique(np.round(p,11),axis=0)*1.00000001
 factor=max(1.,np.max(p@vertices.T))
 return np.ascontiguousarray(vertices/(factor+1e-7)),np.ascontiguousarray(p)
def hullcheck(i,boxes,nodes=10000,depth=24):
 v,n=polyinput(i)
 b=np.ascontiguousarray(boxes,dtype='d').reshape(-1,3)
 assert 0<depth<30 and b.min()>0 and b.max()<40
 ans=np.zeros(len(b),'i')
 polys(len(b),b.ctypes.data,v.ctypes.data,len(v),n.ctypes.data,len(n),nodes,depth,ans.ctypes.data)
 return ans
if __name__=='__main__':
 for name in ['triangle','pentagon','diamond','oval','round','softgel','caplet','capsule','hexagon']:
  ids=np.flatnonzero(sh==name)
  if len(ids)>200:ids=ids[:10]
  t=time.time()
  cnt=np.stack([hullcheck(j,[d[j]+.5,d[j]*1.2,d[j]*1.3],18000,26)for j in ids])
  print(name,len(ids),np.sum(cnt>0,0),np.percentile(abs(cnt[:,0]),[10,50,90,100]),np.min(cnt[:,0]),round(time.time()-t,3),flush=True)
