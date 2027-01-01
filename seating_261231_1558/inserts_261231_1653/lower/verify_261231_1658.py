"""Independent certificate check. Needs only NumPy and the included geometry library.
Matrices act on row vectors in the order length, width, thickness. No optimizer or solver calls.
"""
from pathlib import Path
from itertools import combinations
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'library'))
from catalog_261231_1610 import Catalog

def verify(path,lib):
    proof=json.loads(Path(path).read_text())
    ids=proof['ids']
    assert ids==sorted(set(ids)) and proof['allowance_mm']==.5
    assert proof['single_pose'] in ('canonical','all_axes')
    v={i:lib.vertices(i).astype(float)[:,[2,0,1]] for i in ids}
    d={i:np.ptp(v[i],axis=0) for i in ids}
    if proof['single_pose']=='all_axes':d={i:np.sort(a)[::-1] for i,a in d.items()}
    else:assert all(x>=y for x,y,z in d.values()), 'in-plane rotation argument requires sorted length and width'
    todo=set(combinations(ids,2))
    margins=[]
    for e in proof['witnesses']:
        i,j=e['pair']
        assert (i,j) in todo and e['body'] in (i,j)
        todo.remove((i,j))
        b=np.maximum(d[i],d[j])+.50
        assert max(abs(b-e['box']))<1e-9
        n=np.array(e['normal'])
        assert n.shape==(3,) and abs(n@n-1)<1e-10
        q=[]
        for R,t in e['copies']:
            R,t=np.asarray(R),np.asarray(t)
            assert R.shape==(3,3) and t.shape==(3,)
            assert abs(np.linalg.det(R)-1)<1e-10 and np.max(abs(R@R.T-np.eye(3)))<1e-10
            q.append(v[e['body']]@R+t)
        assert len(q)==2
        wall=np.min(b/2-np.abs(q))
        gap=np.min(q[1]@n)-np.max(q[0]@n)
        assert wall>1e-6 and gap>1e-6,(i,j,wall,gap)
        margins.append((wall,gap))
    assert not todo
    print(Path(path).name,proof['single_pose'],len(ids),'shapes,',len(margins),
          'verified pairs, min wall and separating gaps in mm',np.min(margins,axis=0))
    return proof

if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not disable certificate checks with -O')
    lib=Catalog(extended=True)
    for path in sys.argv[1:] or sorted(HERE.glob('*.json')):
        verify(path,lib)
