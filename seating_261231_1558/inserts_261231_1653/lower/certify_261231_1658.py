"""Find explicit simultaneous placements, including proper rotation matrices."""
import sys,json
from pathlib import Path
from itertools import combinations
from datetime import datetime
import numpy as np
from rotate_261231_1657 import rotations,prep,PERM,Catalog,F
HERE=Path(__file__).resolve().parent
SWAPS22=[169,188,781,1064,2038,3051,4301,4613,4916,5508,5660,5667,6020,6665,7290,7342,7369,7381,7592,7855,10987,11305]

def prove(ids,sorted_axes=True,step=7.5,allow=.5):
    lib=Catalog(extended=True)
    poses=rotations(step)
    cells={}; dims={}; raw={}
    for i in ids:
        v=lib.vertices(i).astype(float)[:,[2,0,1]]
        raw[i]=v
        L=np.ptp(v,axis=0)
        dims[i]=np.sort(L)[::-1] if sorted_axes else L
        cells[i]=prep(lib,i,poses)
    pairs=[]
    for i,j in combinations(sorted(ids),2):
        M=np.maximum(dims[i],dims[j])+allow
        best=-np.inf
        for b in (i,j):
            sizes,cuts,normals=cells[b]
            for order in PERM:
                slack=M[order]-sizes
                gap=np.einsum('ijk,ik->ij',cuts[:,:,:3],slack)-cuts[:,:,3]
                room=np.minimum(slack.min(1)[:,None]/2,gap/(1+2*cuts[:,:,:3].sum(2)))
                idx=np.unravel_index(np.argmax(room),room.shape)
                if room[idx]>best:
                    best=room[idx]
                    p=np.eye(3)[order]
                    p[0]*=np.linalg.det(p)
                    R=poses[idx[0]]@p
                    n=normals[idx]@p
                    pick=b,R,n
        assert best>0,(i,j,best)
        b,R,n=pick
        transforms=[]
        for matrix,side in ((R,-1),(F@R,1)):
            v=raw[b]@matrix
            off=-(v.min(0)+v.max(0))/2 + side*np.sign(n)*(M-np.ptp(v,axis=0)-1.9998*best)/2
            transforms.append([matrix.round(14).tolist(),off.round(13).tolist()])
        pairs.append(dict(pair=[i,j],body=b,box=M.round(12).tolist(),normal=n.round(14).tolist(),copies=transforms))
    return dict(single_pose='all_axes' if sorted_axes else 'canonical',allowance_mm=allow,ids=sorted(ids),witnesses=pairs)

def write(ids,sorted_axes=True,step=7.5):
    record=prove(ids,sorted_axes,step)
    stem=record['single_pose']+'_'+str(len(ids))+'_'+datetime.now().strftime('%y%m%d_%H%M')
    dst=HERE/(stem+'.json')
    with dst.open('x')as f:json.dump(record,f,separators=(',',':'))
    print(dst.name)
    return dst
if __name__=='__main__':write(SWAPS22)
