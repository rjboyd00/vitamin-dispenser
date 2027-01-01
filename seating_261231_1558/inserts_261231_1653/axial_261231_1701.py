from optimize_261231_1659 import *
axial=np.ceil((d[:,0]+.5-2e-6)*20)/20+1e-5
def varying(s):
  w,t=s
  ids=np.flatnonzero((d[:,1]+.50<=w)&(d[:,2]+.50<=t)&(2*d[:,1]>w)&(2*d[:,2]>t)&(d.prod(1)*3.40>=w*t*axial))
  if len(ids)==0:return ids
  boxes=np.column_stack((axial[ids],np.full(len(ids),w),np.full(len(ids),t)))
  ok=check(e[ids],boxes,1650,22)>0
  return ids[ok]
def constant(i,w):
  return np.column_stack((np.full(len(w),axial[i]),w))
def hullplus(x,b,ids,steps=4000):
 X=x.tocsc();todo=[];labels=[]
 for i in ids:
  ok=(b[:,0]>=d[i,1]+.50)&(b[:,1]>=d[i,2]+.50)&(b[:,0]<2*d[i,1])&(b[:,1]<2*d[i,2])
  ok&=(np.prod(b,axis=1)*axial[i]<=d[i].prod()*3.3)
  ok[X.indices[X.indptr[i]:X.indptr[i+1]]]=False
  if ok.any():
   js=np.flatnonzero(ok)
   labels.append((i,js));todo.append((i,constant(i,b[js]),steps))
 if not todo:return x
 print('hull checks',sum(len(js)for i,js in labels),flush=True)
 idx=[];cols=[]
 with mp.get_context('spawn').Pool(4) as pool:
  for (i,js),ok in zip(labels,pool.imap(more,todo,chunksize=3)):
   idx.extend(js[ok]);cols.extend([i]*int(ok.sum()))
 return x+csr_matrix((np.ones(len(idx),'B'),(idx,cols)),shape=x.shape)
def trial():
 from itertools import product
 b=np.array([(w,h)for w,h in product(ladder(3.,22,1.085),ladder(1.6,12.,1.085))if h<=1.8*w and w<=h*6])
 x=build(b,varying)
 x=hullplus(x,b,np.flatnonzero(np.isin(sh,['triangle','pentagon','diamond','hexagon'])))
 miss=np.flatnonzero(x.sum(0).A1==0)
 if len(miss):
  B=np.unique(np.ceil((d[miss,1:]+.5-1e-6)*20)/20+1e-5,axis=0)
  X=hullplus(build(B,varying),B,miss)
  x,b=combine([x,X],[b,B])
 print('missing',np.flatnonzero(x.sum(0).A1==0))
 store(x,b,'axialdata')
 solve(x,b,'axial',20)
if __name__=='__main__':trial()
