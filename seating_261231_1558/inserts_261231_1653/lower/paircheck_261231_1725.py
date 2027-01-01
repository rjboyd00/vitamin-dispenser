"""Check explicit placements exactly with scaled integers. No search or solver."""
from itertools import combinations
from pathlib import Path
import json,sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / 'library'))
from catalog_261231_1610 import Catalog


def rational_rotation(q):
    x,y,z,w = q
    v = sum(k*k for k in q)
    assert v>0
    r = [[v-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
         [2*(x*y+z*w), v-2*(x*x+z*z), 2*(y*z-x*w)],
         [2*(x*z-y*w), 2*(y*z+x*w), v-2*(x*x+y*y)]]
    return v,np.array(r,object)


def verify(path):
    lib = Catalog(extended=True)
    record=json.loads(Path(path).read_text())
    axial=record['axis_adjustable']
    ids=record['ids']
    assert ids==sorted(set(ids)) and isinstance(axial,bool)
    raw={i:lib.vertices(i).astype(float)[:,[2,0,1]] for i in ids}
    denominator=max(float(x).as_integer_ratio()[1] for p in raw.values() for x in p.flat)
    scale=denominator*1000000
    def scaled(z):
        a,b=float(z).as_integer_ratio()
        assert scale%b==0
        return a*(scale//b)
    vertices={i:np.vectorize(scaled,otypes=[object])(v) for i,v in raw.items()}
    dims={i:np.sort(np.ptp(v,axis=0))[::-1] for i,v in vertices.items()}
    pairs=set(combinations(ids,2))
    gaps=[]
    for i,j,k,q,n in record['pairs']:
        pairs.remove((i,j))
        assert k in (i,j) and len(n)==3 and all(type(a)==int for a in q+n)
        box=np.maximum(dims[i],dims[j])+scale//2
        if axial:box[0]=dims[k][0]+scale//2
        den,R=rational_rotation(q)
        box=box*den
        a=vertices[k]@R
        b=(vertices[k]*np.array([-1,-1,1],object))@R
        # Place each rigid copy against its own supporting walls with 1e-6 mm of air.
        edge=box-2*den*denominator
        assert np.min(edge-np.ptp(a,axis=0))>=0 and np.min(edge-np.ptp(b,axis=0))>=0
        n=np.array(n,object)
        a=2*a+np.where(n>=0,-edge-2*a.min(0),edge-2*a.max(0))
        b=2*b+np.where(n>=0,edge-2*b.max(0),-edge-2*b.min(0))
        assert np.all(np.abs(a)<=edge) and np.all(np.abs(b)<=edge)
        separation=min(b@n)-max(a@n)
        assert separation>0,(i,j,separation)
        gaps.append(separation/(2*scale*den*sum(abs(n))))
    assert not pairs
    print(Path(path).name,'axis adjustable',axial,len(ids),'rows',len(gaps),
          'pairs, min separating gap >=',min(gaps),'mm')
    return len(ids)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Verification requires assertions')
    for name in sys.argv[1:]:verify(name)
