from optimize_261231_1659 import *
def localjob(fname,tag,nsteps=80000):
 x,b=read(fname);x,b,h=prune(x,b)
 A=x[:,h].tocsr();print('search',A.shape,A.nnz,flush=True)
 idx=A.indices.astype(np.int32);off=A.indptr.astype(np.int32)
 opt=ct.CDLL(str(ROOT/'local_261231_1709.dylib')).improve
 opt.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p];opt.restype=ct.c_int
 prior=np.zeros(len(b))
 best=len(b);t=time.time()
 for seed in range(8):
  if seed==1:
   r=linprog(np.ones(len(b)),-A.T.tocsr(),-np.ones(len(h)),bounds=(0,None),options={'threads':2})
   print('LP bound',r.fun,flush=True)
   prior=np.sqrt(r.x)*.80
  result=np.full(len(b),-1,np.int32)
  got=opt(*A.shape,idx.ctypes.data,off.ctypes.data,result.ctypes.data,nsteps,seed,prior.ctypes.data)
  ids=np.flatnonzero(result)
  assert got==len(ids)and(x[ids].sum(0).A1>=1).all()
  print('seed',seed,got,round(time.time()-t,1),flush=True)
  if got<best:
   best=got
   path=ROOT/(tag+'_'+str(got)+'_'+stamp()+'.npz')
   with path.open('xb')as f:np.savez_compressed(f,b=b[ids],hits=x[ids].toarray().astype('B'))
   print('saved',path.name,flush=True)
if __name__=='__main__':localjob(sys.argv[1],sys.argv[2],int(sys.argv[3]))
