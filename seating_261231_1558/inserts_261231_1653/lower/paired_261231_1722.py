"""Two-pose geometric obstruction graphs for the dispenser library."""
from rotate_261231_1657 import *
from expand_261231_1701 import tilt, SWAPS22, CANONICAL
import json
from datetime import datetime

@njit
def improve(G,ix,dim,sz,planes,perm,tol,axial):
    M=np.empty(3)
    for j in range(len(dim)):
        if ix==j or G[ix,j]:continue
        for k in range(3):M[k]=max(dim[ix,k],dim[j,k])+.50-2*tol
        if axial:M[0]=dim[ix,0]+.50-2*tol
        if min(2*dim[ix,0]-M[0],2*dim[ix,1]-M[1],2*dim[ix,2]-M[2]) < -tol:
            G[ix,j]=G[j,ix]=1
            continue
        hit=False
        for r in range(len(sz)):
            for it in range(6):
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


def search(axial,res):
    lib=Catalog(extended=True)
    start=time.monotonic()
    ids=np.unique(np.r_[candidates(lib,res),SWAPS22,CANONICAL,
        *(json.loads(p.read_text())['ids'] for p in HERE.glob('all_axes_22*.json'))])
    dim=np.array([np.sort(np.ptp(lib.vertices(i).astype(float),axis=0))[::-1] for i in ids])
    G=np.zeros((len(ids),len(ids)),np.uint8)
    simple=rotations(7.5)
    tilts=tilt()
    for j,i in enumerate(ids):
        poses=tilts if lib.rows[i]['shape'] in ['triangle','diamond','pentagon'] else simple
        sizes,planes,_=prep(lib,i,poses)
        improve(G,j,dim,sizes,planes,PERM,.00002,axial)
        if j%500==0:print(j,len(ids),round(time.monotonic()-start,2),flush=True)
    print('graph',axial,len(ids),G.mean(),round(time.monotonic()-start,2),flush=True)
    out=HERE/(('moving' if axial else 'static')+datetime.now().strftime('_%y%m%d_%H%M.npz'))
    with out.open('xb') as fp:np.savez_compressed(fp,ids=ids,A=np.packbits(G,axis=1),dim=dim)
    hunt(G,ids,15000,seed=641,prior=[] if axial else SWAPS22)

if __name__=='__main__':search(bool(int(sys.argv[1])),int(sys.argv[2]))
