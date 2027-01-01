"""Search over common fixed pocket dimensions. Distances are finished internal spans in mm."""
from evaluate_261231_1657 import *
from scipy.sparse import csr_matrix,save_npz,load_npz,vstack
from datetime import datetime
import multiprocessing as mp
from itertools import product
a=np.load(ROOT/'cores_261231_1657.npy')
raw=a[:,:3]
d=sorted_dims(raw)
e=sorted_dims(raw*a[:,3:])
sh=np.array([r['shape']for r in lib.rows])
regular=sh!='triangle'
def ladder(low,high,step,offset=0):
 x=low*step**(np.arange(100)+offset)
 return np.unique(np.ceil(x[x<high]*10)*.1+.00001)
def lattice(ratio,offset=0):
 ax=[ladder(lo,hi,ratio,offset)for lo,hi in [(4.35,34.5),(3.,23.9),(1.62,13.5)]]
 return np.array([(l,w,t)for l,w,t in product(*ax)if l>=w>=t and l<=5.6*w and w<=6*t and t<=11.69 and w<=21.2 and l<=30.25])
def access(b,slack=.5,mask=regular,steps=1100,depth=21):
 ind=np.flatnonzero(mask & (d[:,0]+slack<=b[0])&(d[:,1]+slack<=b[1])&(d[:,2]+slack<=b[2])&
                (2*e[:,0]>b[0])&(2*e[:,1]>b[1])&(2*e[:,2]>b[2])&(e.prod(1)*3.30>=b.prod()))
 if len(ind)==0:return ind
 return ind[check(e[ind],b,steps,depth)>0]
def job(b):
 return access(b)
def build(boxes,func=job,workers=5):
 index=[];ptr=[0];start=time.time()
 if workers:
  ctx=mp.get_context('spawn')
  pool=ctx.Pool(workers)
  it=pool.imap(func,boxes,chunksize=12)
 else:it=map(func,boxes)
 for n,ids in enumerate(it):
  index.extend(ids.tolist());ptr.append(len(index))
  if n%1000==999:print(n+1,'of',len(boxes),'edges',len(index),'seconds',round(time.time()-start,1),flush=True)
 if workers:pool.close();pool.join()
 return csr_matrix((np.ones(len(index),'B'),index,ptr),shape=(len(boxes),len(a)))
def stamp():return datetime.now().strftime('%y%m%d_%H%M')
def store(cols,boxes,stem):
 x=ROOT/(stem+'_'+stamp())
 assert not x.with_suffix('.npz').exists()
 np.savez_compressed(x.with_suffix('.npz'),indices=cols.indices,indptr=cols.indptr,b=boxes,n=len(a))
 print(x,len(boxes),cols.nnz,'missing',np.sum(cols.sum(0)==0),flush=True)
def read(fname):
 x=np.load(fname)
 return csr_matrix((np.ones(len(x['indices']),'B'),x['indices'],x['indptr']),shape=(len(x['b']),int(x['n']))),x['b']
if __name__=='__main__':
 boxes=lattice(float(sys.argv[1]),float(sys.argv[2]))
 print(len(boxes))
 cols=build(boxes)
 store(cols,boxes,'grid'+sys.argv[1].replace('.','')+'x'+sys.argv[2].replace('.',''))
