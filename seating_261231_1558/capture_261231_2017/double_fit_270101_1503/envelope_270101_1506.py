"""Cover- and rib-aware containment screen for rigid convex bodies. Lengths in mm."""
from pathlib import Path
import sys
from functools import lru_cache
import numpy as np
from scipy.spatial import HalfspaceIntersection
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'inserts_261231_1653'))
from polish_261231_1659 import lib,polyinput,polys,hullcheck
F=np.sqrt(21.8**2-4.58**2)-4.66-.55
@lru_cache(maxsize=50)
def core(i,r):
    _,n=polyinput(i)
    rad=r*np.linalg.norm(n,axis=1)
    assert rad.max()<1-1e-5
    k=HalfspaceIntersection(np.c_[n,rad-1+1e-6],np.zeros(3)).intersections
    k=np.ascontiguousarray(np.unique(np.round(k,9),axis=0))
    assert np.max(k@n.T+rad)<1-1e-7
    return k,n

def certificate(i,floors,r=1.25,tol=.1,runout=.295,length=15.48,width=6.77,nodes=50000,depth=28):
    k,n=core(i,r)
    top=22.5001+runout+tol
    delta=np.sqrt(r*r-max(0.,top-r-21.2799)**2)-.0001
    assert delta>.175+tol and np.hypot((width+tol)*.5-delta,top-r)<21.999
    b=np.ascontiguousarray([[length+tol-2*delta,width+tol-2*delta,top-f-2*r] for f in floors],dtype='d')
    assert b.min()>0
    ans=np.zeros(len(b),'i')
    polys(len(b),b.ctypes.data,k.ctypes.data,len(k),n.ctypes.data,len(n),nodes,depth,ans.ctypes.data)
    return ans
