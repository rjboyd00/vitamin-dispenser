from optimize_261231_1659 import *
def lp(x,b):
 X,B,h=prune(x,b)
 A=X[:,h].T.tocsr()
 r=linprog(np.ones(len(B)),-A,-np.ones(len(h)),bounds=(0,None),options={'threads':2})
 y=-r.ineqlin.marginals
 print('lp',r.fun,len(h),sum(y>1e-5),flush=True)
 return B[r.x>1e-6],h[y>1e-5],y[y>1e-5],h
def choose(boxes,I,Y,p=650):
 # approximate difficult shapes just to nominate new dimensions. Full proof is required afterwards.
 zz=[];scores=[]
 fake=e[I].copy()
 for cls,f in [('triangle',.924),('pentagon',.966),('diamond',.963),('hexagon',.98)]:
  mask=sh[I]==cls;fake[mask]=d[I[mask]]*f
 ds=d[I]+.50
 for i in range(0,len(boxes),256):
  b=boxes[i:i+256]
  ok=np.ones((len(b),len(I)),bool)
  for k in range(3):ok&=(b[:,k,None]>=ds[None,:,k])&(b[:,k,None]<2*fake[None,:,k])
  ok&=b.prod(1)[:,None]<3.20*fake.prod(1)[None,:]
  u,v=np.nonzero(ok)
  ok[u,v]=check(fake[v],b[u],360,18)>0
  weight=ok@Y
  for j in np.flatnonzero(weight>1.03):
   zz.append(int(j)+i);scores.append(weight[j])
 if not zz:return np.empty((0,3))
 z=boxes[zz]
 # Diversify high-score nominations at three aspect scales.
 seen=set();keep=[]
 order=np.argsort(-np.array(scores))
 for size in (.12,.07,.046):
  for ix in order:
   if ix in seen:continue
   label=tuple(np.round(np.log(z[ix])/size))
   if label not in seen:
    keep.append(ix);seen.add(label);seen.add(ix)
    if len(keep)>=p:break
  if len(keep)>=p:break
 print('rank',len(boxes),len(zz),len(keep),max(scores),flush=True)
 return z[keep]
def corners(I,rng):
 v=np.ceil((d[I]+.5-1e-6)*20)*.05+.00001
 out=[]
 for i,x in enumerate(v):
  oks=(v<=1.85*x).all(1)&(v>=x/1.85).all(1)&(v[:,0]<=x[0])
  y=v[oks]
  if not len(y):continue
  j=y[y[:,1]>=x[1]];k=y[y[:,2]>=x[2]]
  if not len(j) or not len(k):continue
  idx,idy=np.nonzero((j[:,None,1]>=k[None,:,1])&(k[None,:,2]>=j[:,None,2]))
  a=np.column_stack([np.full(len(idx),x[0]),j[idx,1],k[idy,2]])
  for u in [j[idx],k[idy],x[None,:]]:
   m=(a.prod(1)<=3.4*np.maximum(u-.5,1.).prod(1))
   a[~m]=np.inf
  a=a[np.isfinite(a[:,0])]
  if len(a)>140:a=a[rng.choice(len(a),140,False)]
  out.append(a)
 return np.vstack(out)
def enrich(x,b,steps=2):
 rng=np.random.default_rng(410)
 for j in range(steps):
  support,I,y,h=lp(x,b)
  raw=np.column_stack((d[I]+.5,))
  wiggle=np.ceil((np.repeat(support,9,axis=0)*rng.uniform(.91,1.08,(len(support)*9,3)))*20)*.05+.00001
  pts=np.unique(np.vstack((wiggle,corners(I,rng))),axis=0)
  pts=pts[(pts[:,0]<=30.25)&(pts[:,1]<=21.2)&(pts[:,2]<=11.75)&(np.diff(pts,axis=1).max(1)<=0)]
  print('candidate count',len(pts),flush=True)
  moreboxes=choose(pts,I,y)
  if not len(moreboxes):break
  ext=build(moreboxes)
  ix=np.flatnonzero(np.isin(sh,['triangle','pentagon','diamond','hexagon']))
  ext=supplement(ext,moreboxes,ix,steps=2800,limit=2.7)
  x,b=combine([x,ext],[b,moreboxes])
  print('covered',len(b),x.nnz,flush=True)
 return x,b
if __name__=='__main__':
 z=[read(f)for f in sys.argv[1:]]
 x,b=combine(*zip(*z));x,b=enrich(x,b,steps=3)
 store(x,b,'enhanced')
 solve(x,b,'expanded',45)
