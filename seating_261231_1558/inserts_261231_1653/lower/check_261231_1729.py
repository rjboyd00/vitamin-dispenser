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


def reject(ids,pairs,anchors):
    graph={i:set() for i in ids}
    for i,j in pairs:
        graph[i].add(j)
        graph[j].add(i)
    def single(assignment):
        queue=[i for i,k in assignment.items() if k.bit_count()==1]
        while queue:
            i=queue.pop()
            k=assignment[i]
            for j in graph[i]:
                if assignment[j]&k:
                    assignment[j]^=k
                    if not assignment[j]:return False
                    if assignment[j].bit_count()==1:queue.append(j)
        return True
    a={i:(1<<len(anchors))-1 for i in ids}
    for j,i in enumerate(anchors):a[i]=1<<j
    while single(a):
        change=False
        for i,k in a.items():
            if k.bit_count()!=2:continue
            b=k&-k
            for bit in [b,k^b]:
                trial=a.copy()
                trial[i]=bit
                if not single(trial):
                    a[i]^=bit
                    change=True
                    break
            if change:break
        if not change:return False
    return True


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
    assert not axial
    pairs=set()
    active=[]
    gaps=[]
    for i,j,k,q,n in record['pairs']:
        assert i in ids and j in ids and i<j and (i,j) not in pairs
        pairs.add((i,j))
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
    base=record["initial_clique"]
    assert len(base)==len(set(base)) and set(base)<=set(ids)
    assert all(tuple(sorted(pair)) in pairs for pair in combinations(base,2))
    # Each row initially takes its own box. Later rows may only use a box
    # that does not conflict with any row already forced into that box.
    active=[[i] for i in base]
    order=record["forced_order"]
    assert set(base+order)<=set(ids)
    for k,i in enumerate(order):
        possible=[j for j,b in enumerate(active)
                  if all(tuple(sorted((i,v))) not in pairs for v in b)]
        if k==len(order)-1:
            assert not possible
            print("Row", i, "conflicts with every one of", len(base), "boxes.")
        else:
            assert len(possible)==1
            active[possible[0]].append(i)
    assert order
    for i in order:
        assert reject(ids,pairs,base+[i]),i
    print("Lower bound",len(base)+2)
    print(Path(path).name,'axis adjustable',axial,len(ids),'rows',len(gaps),
          'pairs, min separating gap >=',min(gaps),'mm')
    return len(base)+2


if __name__=='__main__':
    if not __debug__:raise SystemExit('Verification requires assertions')
    for name in sys.argv[1:]:verify(name)
