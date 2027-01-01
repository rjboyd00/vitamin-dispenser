from polish_261231_1659 import *
from scipy.optimize import milp,Bounds,LinearConstraint,linprog
from scipy.sparse import hstack
from collections import Counter
import warnings
warnings.filterwarnings('ignore',message="Unrecognized options detected")
def more(task):
 i,b,steps=task
 return hullcheck(i,b,steps,24)>0
def supplement(x,b,ids,slack=.5,steps=3000,limit=3.12):
 # Test the actual shape where the ellipsoid does not suffice.
 X=x.tocsc();todo=[];labels=[]
 vol=np.prod(b,axis=1)
 for i in ids:
  ok=(b[:,0]>=d[i,0]+slack)&(b[:,1]>=d[i,1]+slack)&(b[:,2]>=d[i,2]+slack)
  ok&=(b[:,0]<2*d[i,0])&(b[:,1]<2*d[i,1])&(b[:,2]<2*d[i,2])&(vol<=d[i].prod()*limit)
  ok[X.indices[X.indptr[i]:X.indptr[i+1]]]=False
  if not ok.any():continue
  js=np.flatnonzero(ok)
  labels.append((i,js));todo.append((i,b[js],steps))
 print('extra hull tests',sum(len(t[1]) for t in labels),'for',len(ids),'pills',flush=True)
 if not todo:return x
 idx=[];cols=[]
 with mp.get_context('spawn').Pool(6) as pool:
  for (i,js),ok in zip(labels,pool.imap(more,todo,chunksize=3)):
   idx.extend(js[ok]);cols.extend([i]*int(ok.sum()))
 y=csr_matrix((np.ones(len(idx),'B'),(idx,cols)),shape=x.shape)
 return x+y
def combine(xs,bs):
 X=vstack(xs).tocsr();B=np.vstack(bs)
 b,ids=np.unique(B,axis=0,return_inverse=True)
 H=csr_matrix((np.ones(len(B),'B'),(ids,np.arange(len(B)))),shape=(len(b),len(B)))
 x=H@X
 x.data[:]=1
 good=x.indptr[1:]>x.indptr[:-1]
 return x[good],b[good]
def prune(X,b):
 # identical columns, and identical or dominated constraints
 X=X.tocsr();X.sort_indices()
 def uniq(x):
  dct={}
  for i in range(x.shape[0]):
   k=x.indices[x.indptr[i]:x.indptr[i+1]].tobytes()
   if k not in dct:dct[k]=i
  return sorted(dct.values())
 X=X.astype(float)
 sel=uniq(X);x=X[sel];b=b[sel];A=x.T.tocsr()
 A.sort_indices()
 assert np.diff(A.indptr).min()>0
 sel=uniq(A)
 G=A[sel]
 # Drop a row if all candidates covering some other, more restrictive row also cover it.
 from numba import njit
 @njit
 def keep(ind,ptr,n):
  alive=np.ones(len(ptr)-1,np.uint8)
  seen=np.zeros(n,np.int32)
  by_first=np.full(n,-1,np.int32)
  nxt=np.full(len(ptr)-1,-1,np.int32)
  for i in np.argsort(np.diff(ptr)):
   for u in range(ptr[i],ptr[i+1]):seen[ind[u]]=i+1
   for u in range(ptr[i],ptr[i+1]):
    j=by_first[ind[u]]
    while j>=0:
     subset=True
     for v in range(ptr[j]+1,ptr[j+1]):
      if seen[ind[v]]!=i+1:subset=False;break
     if subset:alive[i]=0;break
     j=nxt[j]
    if alive[i]==0:break
   if alive[i]:
    k=ind[ptr[i]];nxt[i]=by_first[k];by_first[k]=i
  return alive
 hard=np.array(sel)[keep(G.indices,G.indptr,x.shape[0])>0]
 return x,b,hard
def solve(x,b,tag,seconds=20,inc=None):
 X,B,hard=prune(x,b)
 print('reduced',X.shape,'hard',len(hard),flush=True)
 A=X[:,hard].T.tocsr();N=len(B)
 t=time.monotonic()
 R=milp(np.ones(N),integrality=np.ones(N),constraints=LinearConstraint(A,1.,np.inf),
      bounds=Bounds(0,1),options={'time_limit':seconds,'mip_rel_gap':0.,'threads':3,'disp':False,'random_seed':61})
 print('seconds',round(time.monotonic()-t,2),R.message,'cost',R.fun,'bound',R.mip_dual_bound,flush=True)
 if R.x is None:return
 ids=np.flatnonzero(R.x>.5)
 assert (X[ids].sum(0).A1>=1).all()
 path=ROOT/(tag+'_'+str(len(ids))+'_'+stamp()+'.npz')
 with path.open('xb') as f:np.savez_compressed(f,b=B[ids],hits=X[ids].toarray().astype('B'),lower=R.mip_dual_bound,time=seconds)
 print(path.name,flush=True)
 return B[ids]
def initial(src,tag):
 x,b=read(src)
 x=supplement(x,b,np.flatnonzero(np.isin(sh,['triangle','pentagon','diamond','hexagon'])),limit=2.67)
 missing=np.flatnonzero(x.sum(0).A1==0)
 print('left',len(missing),Counter(sh[missing]))
 if len(missing):
  extra=np.unique(np.ceil((d[missing]+.5-1e-7)*100)*.01+.00001,axis=0)
  q=build(extra)
  q=supplement(q,extra,np.flatnonzero(np.isin(sh,['triangle','pentagon','diamond','hexagon'])),steps=5000)
  x,b=combine([x,q],[b,extra])
 print('missing',np.flatnonzero(x.sum(0).A1==0))
 store(x,b,tag+'data')
 solve(x,b,tag,15)
if __name__=='__main__':initial(sys.argv[1],sys.argv[2])
