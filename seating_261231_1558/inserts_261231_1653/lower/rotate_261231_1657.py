"""Construct diagonal double placements by rotating two bodies toward opposite box corners."""
from search_261231_1654 import *
FIX=np.array([24,131,781,1047,1075,2904,3381,3859,4873,5061,5508,5660,6310,6484,6861,8264,10453,10798,11233,12104])
SWAP=np.array([24,1050,2904,4281,5061,5508,5509,5660,5997,6020,6311,6385,7381,7492,10878,11233,11550,12111])
F=np.diag([-1.,-1.,1.])
def rot(k,a):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a))
    v=np.eye(3)
    i,j=(k+1)%3,(k+2)%3
    v[i,i]=v[j,j]=c
    v[i,j],v[j,i]=s,-s
    return v
def rotations(step):
    if step<0:
        return np.concatenate([rotations(7.5), np.array([rot(i,a)@rot(j,b)for i in range(3)for j in range(3)if i!=j for a in [15.,30.,45.]for b in [15.,30.,45.]]), rotations(-step)])
    return np.array([np.eye(3)]+[rot(k,a)for k in range(3) for a in np.arange(step,45.01,step)])

def prep(lib,i,rots):
    v=lib.vertices(i).astype(float)[:,[2,0,1]]
    a,b,c=v[lib.faces(i)].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=np.linalg.norm(n,axis=1)[:,None]
    n=n[np.unique(np.round(n,6),axis=0,return_index=True)[1]]
    A=v@rots
    B=v@F@rots
    sa,sb=np.ptp(A,axis=1),np.ptp(B,axis=1)
    ca,cb=.5*(A.min(1)+A.max(1)),.5*(B.min(1)+B.max(1))
    # For each face normal, measure the required projected distance between bounding-box centers.
    norms=n@rots
    diff=ca-cb
    sup=(v@n.T).max(0)-(v@F@n.T).min(0)
    requirements=sup[None,:]-np.einsum('ijk,ik->ij',norms,diff)
    rows=np.concatenate((abs(norms),requirements[:,:,None]),axis=2)
    rows=np.ascontiguousarray(rows)
    return np.maximum(sa,sb),rows,norms

@njit
def upgrade(G,ix,dim,sz,planes,perm,limit,allow,tol):
    M=np.empty(3)
    for j in range(len(dim)):
        if ix==j or G[ix,j]:continue
        for k in range(3):M[k]=max(dim[ix,k],dim[j,k])+allow-2*tol
        hit=False
        for r in range(len(sz)):
            for it in range(limit):
                dx=M[perm[it,0]]-sz[r,0]
                dy=M[perm[it,1]]-sz[r,1]
                dz=M[perm[it,2]]-sz[r,2]
                if min(dx,dy,dz)<0:continue
                for f in range(planes.shape[1]):
                    q=planes[r,f]
                    if q[0]*dx+q[1]*dy+q[2]*dz>q[3]+tol:
                        hit=True
                        break
                if hit:break
            if hit:break
        if hit:G[ix,j]=G[j,ix]=1

def solve_rot(res,step,reps,mode,prior=(),seed=42):
    start=time.monotonic()
    lib=Catalog(extended=True)
    ids=np.unique(np.r_[candidates(lib,res),FIX,SWAP,np.asarray(prior,int)])
    d=np.array([np.ptp(lib.vertices(i).astype(float)[:,[2,0,1]],axis=0)for i in ids])
    base=np.sort(d,axis=1)[:,::-1].copy() if mode=='sorted' else d
    rots=rotations(step)
    empty=np.zeros((len(d),0,4))
    G=graph(d,empty,.50,PERM,6,TOL,mode=='sorted')
    print('preliminary graph',len(ids),len(rots),G.mean(),round(time.monotonic()-start,1),flush=True)
    for j,i in enumerate(ids):
        sizes,f,n=prep(lib,i,rots)
        upgrade(G,j,base,sizes,f,PERM,6,.50,TOL)
        if (j+1)%1000==0:print(j,round(time.monotonic()-start,1),flush=True)
    print('built',G.mean(),round(time.monotonic()-start,1),flush=True)
    pri=prior if len(prior) else FIX if mode!='sorted' else SWAP
    arr=hunt(G,ids,reps,seed,prior=pri)
    print('result',mode,len(arr),arr,round(time.monotonic()-start,1),flush=True)
    return arr

if __name__=='__main__':solve_rot(int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
