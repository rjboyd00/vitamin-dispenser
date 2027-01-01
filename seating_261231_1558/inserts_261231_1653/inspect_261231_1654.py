from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'library'))
from catalog_261231_1610 import Catalog
lib=Catalog(extended=True)
def prep(i):
 v=lib.vertices(i).astype(float)[:,[2,0,1]]
 spans=np.ptp(v,axis=0)
 v=(v-(v.max(0)+v.min(0))*.5)/(spans*.5)
 a,b,c=v[lib.faces(i)].transpose(1,0,2)
 norm=np.cross(b-a,c-a)
 den=(norm*a).sum(1)
 assert np.min(abs(den))>1.e-13
 n=norm/den[:,None]
 return spans,n,v
if __name__=='__main__':
 A=[];shape=[]
 for i,r in enumerate(lib.rows):
  d,n,v=prep(i)
  rad=1/np.linalg.norm(n,axis=1).max()
  A.append([*d,rad, rad**3, r['volume_mm3']/d.prod()])
  shape.append(r['shape'])
 A=np.array(A);shape=np.array(shape)
 np.savez('extents_261231_1654.npz',data=A,shape=shape)
 for sh in np.unique(shape):
  B=A[shape==sh]
  print(sh,len(B),np.percentile(B[:,3],[0,10,50,100]).round(4),np.sum((B[:,:3]+.5).prod(1)>=2*B[:,:3].prod(1)*np.maximum(B[:,4],B[:,5])))
 for sh in ['triangle','diamond','round','caplet','capsule','hexagon','pentagon','softgel']:
  i=np.where(shape==sh)[0][0]
  d,n,v=prep(i)
  print(sh,i, 'eq',v[np.abs(v[:,2])<np.min(np.abs(v[:,2]))+.005][:6].round(3).tolist(), 'lim',n[np.linalg.norm(n,axis=1).argmax()].round(4))
