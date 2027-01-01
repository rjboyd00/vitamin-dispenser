"""Generate short integer rotation witnesses and verify against all archived vertices."""
from enrich_261231_1725 import *
from scipy.spatial.transform import Rotation
from paircheck_261231_1725 import verify
from itertools import combinations

def certify(ids,axial):
    lib=Catalog(extended=True)
    dim={i:np.sort(np.ptp(lib.vertices(i).astype(float),axis=0))[::-1] for i in ids}
    poses=np.concatenate([tilt(),packed(),angular()])
    pairs=set(combinations(sorted(ids),2))
    best={pair:0 for pair in pairs}
    witnesses={}
    for i in ids:
        for chunk in np.array_split(poses,6):
            sizes,cuts,normals=prep(lib,i,chunk)
            for j in ids:
                if i==j:continue
                pair=tuple(sorted((i,j)))
                if best[pair]>.002:continue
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
    result=dict(ids=sorted(ids),axis_adjustable=axial,pairs=[witnesses[p] for p in sorted(pairs)])
    stem=('axis' if axial else 'fixed')+f'_pairs_{len(ids)}_'+datetime.now().strftime('%y%m%d_%H%M')
    out=HERE/(stem+'.json')
    with out.open('x') as f:json.dump(result,f,separators=(',',':'))
    verify(out)
if __name__=='__main__':certify(list(map(int,sys.argv[2:])),sys.argv[1]=='axis')
