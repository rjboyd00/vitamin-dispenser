from axial_261231_1701 import *
from enhance_261231_1702 import lp
def run():
 x,b=read(next(ROOT.glob('axialdata*.npz')))
 for j in range(3):
  support,I,y,h=lp(x,b)
  d0=np.unique(np.ceil((d[I,1:]+.50-1e-6)*20)*.05+.00001,axis=0)
  cand=np.unique(np.maximum(d0[:,None],d0[None,:]).reshape(-1,2),axis=0)
  scores=[]
  for w,t in cand:
   ok=np.flatnonzero((d[I,1]+.50<=w)&(d[I,2]+.50<=t)&(2*d[I,1]>w)&(2*d[I,2]>t)&(d[I].prod(1)*3.2>=w*t*axial[I]))
   if not len(ok):continue
   v=I[ok]
   boxes=np.column_stack((axial[v],np.full(len(v),w),np.full(len(v),t)))
   valid=check(e[v],boxes,4500,24)>0
   for k in np.flatnonzero(~valid):
    if sh[v[k]] in ['triangle','pentagon','diamond','hexagon']:
     valid[k]=hullcheck(v[k],boxes[k:k+1],4000)[0]>0
   cost=y[ok[valid]].sum()
   if cost>1.001:scores.append((cost,w,t))
  print('axial',len(cand),len(scores),flush=True)
  if not scores:break
  B=np.array(sorted(scores,reverse=True))[:250,1:]
  X=hullplus(build(B,varying),B,np.flatnonzero(np.isin(sh,['triangle','pentagon','diamond','hexagon'])))
  x,b=combine([x,X],[b,B])
 store(x,b,'endstopdata')
 solve(x,b,'endstop',25)
if __name__=='__main__':run()
