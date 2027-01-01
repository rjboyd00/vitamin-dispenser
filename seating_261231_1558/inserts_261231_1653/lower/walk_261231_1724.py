"""Dynamic local search on rectangle incompatibilities."""
import numpy as np,sys,time
from numba import njit
@njit
def walk(G,best,steps,seed,start):
 n=len(G)
 np.random.seed(seed)
 out=np.zeros(100,np.int64)
 size=0
 improved=-1
 penalty=np.zeros(n,np.int32)
 tenure=np.zeros(n,np.int32)
 last=0
 block=np.zeros(n,np.int32)
 for k in range(steps):
  if k==0 or k-last>75 or size==0:
   block[:]=0;size=0
   if k and np.random.random()<.75:
    for b in best:
     if b<0:break
     if np.random.random()<.55:
      out[size]=b;size+=1;block+=G[b]
   else:
    b=np.random.randint(n)
    out[0]=b;size=1;block+=G[b]
   last=k
  chosen=-1
  best_score=1.e9
  for i in range(n):
   if block[i]>1 or tenure[i]>k:continue
   score=block[i]*10000+penalty[i]+np.random.random()*2
   if score<best_score:chosen=i;best_score=score
  if chosen<0:
   last=-1000
   if size:
    for i in range(size):penalty[out[i]]+=1
   if np.random.random()<.3:
    for i in range(n):penalty[i]=max(0,penalty[i]-1)
   continue
  if block[chosen]:
   for j in range(size):
    if G[chosen,out[j]]:
     b=out[j]
     block-=G[b];size-=1;out[j]=out[size];tenure[b]=k+np.random.randint(6,36)
     break
  else:last=k
  out[size]=chosen;size+=1;block+=G[chosen]
  if size>improved:
   improved=size
   if improved>start:
    best[:]=-1
    best[:size]=out[:size]
    start=improved
    print('new size',size,k)
 return improved
def trial(file,reps):
 src=np.load(file)
 ids=src['ids']
 G=np.unpackbits(src['A'],axis=1)[:,:len(ids)].astype(np.int32)
 assert not G.diagonal().any() and np.array_equal(G,G.T)
 G=1-G
 np.fill_diagonal(G,2)
 best=np.full(100,-1,np.int64)
 top=0
 for t in range(reps):
  z=walk(G,best,30000,t,top)
  if z>top:
   top=z
   x=best[:top]
   assert G[np.ix_(x,x)].sum()==2*top
   print('top',top,sorted(ids[x].tolist()),flush=True)
if __name__=='__main__':trial(sys.argv[1],int(sys.argv[2]))
