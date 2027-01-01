"""Additional clique search with denser triangle sampling. Optional, unnecessary for verification."""
from search_261231_1654 import *
from rotate_261231_1657 import upgrade, prep, rotations, rot
from certify_261231_1658 import SWAPS22
import certify_261231_1658 as certificates
from verify_261231_1658 import verify
CANONICAL=[24,131,169,208,781,1064,2992,3051,3381,4301,4613,4916,5178,5667,6665,6678,7592,7661,7746,7855,11106,11354,12111]
def tilt():
    return np.concatenate([rotations(-3), np.array([rot(2,b)@rot(i,a) for b in np.arange(2.,90.,4.) for a in [5.,10.,15.,20.,30.,45.,60.,-10.] for i in [0,1]])])
def generate(res=10,tol=.01,sort=True):
    start=time.monotonic()
    lib=Catalog(extended=True)
    ids=np.unique(np.r_[candidates(lib,res),SWAPS22,CANONICAL])
    d=np.array([np.ptp(lib.vertices(i).astype(float)[:,[2,0,1]],axis=0)for i in ids])
    base=np.sort(d,axis=1)[:,::-1].copy() if sort else d
    rots=rotations(-3)
    tilts=tilt()
    G=graph(d,np.zeros((len(d),0,4)),.50,PERM,6,tol,sort)
    for j,i in enumerate(ids):
        sizes,f,n=prep(lib,i,tilts if lib.rows[i]['shape'] in ('triangle','diamond')else rots)
        upgrade(G,j,base,sizes,f,PERM,6,.50,tol)
        if (j+1)%1000==0:print(j,'of',len(d),round(time.monotonic()-start,1),flush=True)
    print('built',G.mean(),round(time.monotonic()-start,1),flush=True)
    out=hunt(G,ids,400000,seed=3112,prior=[781])
    print('result',sort,len(out),out,round(time.monotonic()-start,1),flush=True)
    if len(out)>=(22 if sort else 23):
        certificates.rotations=lambda step:tilts
        verify(certificates.write(out,sort),lib)
if __name__=='__main__':generate(int(sys.argv[1]),float(sys.argv[2]),sys.argv[3]=='sorted')
