"""Generate short integer rotation witnesses and verify against all archived vertices."""
from enrich_261231_1725 import *
from scipy.spatial.transform import Rotation
from check_261231_1729 import verify
from color_261231_1726 import database
from itertools import combinations

def certify():
    axial=False
    src,G,_=database("fixedrich_261231_1725.npz")
    positions={int(i):j for j,i in enumerate(src)}
    def incompatible(i,j):return G[positions[i],positions[j]]
    start=list(SWAPS22)
    active=[[i] for i in start]
    order=[10512,9994,12416,8264,2992,7835,10127,11,6056,7373,10878,2178,5705,1012,12111,9967,5178,208]
    order_ids=order.copy()
    ids=start+order
    required=set(combinations(sorted(start),2))
    for i in order:
        open_rows=[]
        for row in active:
            other=next((v for v in row if incompatible(i,v)),None)
            if other is None:open_rows.append(row)
            else:required.add(tuple(sorted((i,other))))
        if open_rows:
            assert len(open_rows)==1
            open_rows[0].append(i)
    ids+=list(map(int,sys.argv[1:]))
    required.update((i,j) for i,j in combinations(sorted(ids),2) if incompatible(i,j))
    lib=Catalog(extended=True)
    dim={i:np.sort(np.ptp(lib.vertices(i).astype(float),axis=0))[::-1] for i in ids}
    poses=np.concatenate([tilt(),packed(),angular()])
    pairs=required
    best={pair:0 for pair in pairs}
    witnesses={}
    for i in ids:
        for chunk in np.array_split(poses,6):
            sizes,cuts,normals=prep(lib,i,chunk)
            for j in ids:
                if i==j:continue
                pair=tuple(sorted((i,j)))
                if pair not in required or best[pair]>.002:continue
                box=np.maximum(dim[i],dim[j])+.50
                if axial:box[0]=dim[i][0]+.50
                for order in PERM:
                    slack=box[order]-sizes
                    mask=slack.min(1)>2.05e-6
                    if not mask.any():continue
                    gap=np.einsum('ijk,ik->ij',cuts[mask,:,:3],slack[mask]-2e-6)-cuts[mask,:,3]
                    value=gap.max()
                    if value<=best[pair]:continue
                    best[pair]=value
                    r,f=np.unravel_index(gap.argmax(),gap.shape)
                    r=np.flatnonzero(mask)[r]
                    perm=np.eye(3)[order]
                    perm[0]*=np.linalg.det(perm)
                    quat=Rotation.from_matrix(chunk[r]@perm).as_quat()
                    normal=normals[r,f]@perm
                    Q=np.rint(quat*1e10).astype(int).tolist()
                    N=np.rint(normal*1e9).astype(int).tolist()
                    witnesses[pair]=[*pair,i,Q,N]
    assert len(pairs)==len(witnesses),pairs-set(witnesses)
    result=dict(ids=sorted(ids),initial_clique=start,forced_order=order_ids,axis_adjustable=axial,pairs=[witnesses[p] for p in sorted(pairs)])
    stem='fixed_bound_24_'+datetime.now().strftime('%y%m%d_%H%M')
    out=HERE/"bounds_261231_1727"/(stem+'.json')
    with out.open('x') as f:json.dump(result,f,separators=(',',':'))
    verify(out)
if __name__=='__main__':certify()
