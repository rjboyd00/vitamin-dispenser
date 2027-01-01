"""Convex caps with preserved V and independent width and ledge height."""
from dataclasses import dataclass
from channel_261230_1533 import cases
import numpy as np
@dataclass(frozen=True)
class Cap:
    style:str='saw'
    outer:float=9.45
    ledge:float=0
    crown:float=0
    track:float=0
CAPS={}
def form(name,drum,parts):
    spec=CAPS[name]
    pars=cases[name]
    b=-24.725 if drum=='H24' else -23.825
    run=b+70.15
    def setting(y): return 27.48-pars.rise*(b-y)/run
    out=[]
    for o in parts:
        v=np.array(o['vertices'])
        if o['role']=='outrigger':
            v[np.isclose(abs(v[:,0]),9.65),0]*=(spec.outer+.2)/9.65
            for i in (1,3,5,7):
                v[i,2]=setting(v[i,1])+((8.56 if drum=='H24' else 7.6)+pars.margin)/2-1.4+spec.ledge+.4*(abs(v[i,0])-spec.outer)
            o=dict(o,vertices=v.tolist())
        if o['role']=='capped_v':
            edges={'saw':[(0,.5),(1,-.5)],'reverse':[(0,-.5),(1,.5)],
            'tent':[(0,-.5),(.5,.5),(1,-.5)],'early':[(0,-.5),(.18,.5),(1,-.5)],
            'late':[(0,-.5),(.82,.5),(1,-.5)],
            'round':[(0,-.5),(.2,.16),(.5,.5),(.8,.16),(1,-.5)],
            'flat':[(0,-.5),(.2,.5),(.8,.5),(1,-.5)],
            'chamfer':[(0,.1),(.14,.36),(1,-.5)]}[spec.style]
            sign=np.sign(v[0,0]);inner=abs(v[0,0]);rim=abs(v[4,0])
            y0,y1=v[0,1],v[2,1]
            verts=[]
            for x in (inner,rim,spec.outer):
                for t,q in edges:
                    y=y0+t*(y1-y0)
                    z=setting(y)+q*pars.relief+min(x,rim)-inner+spec.track+spec.crown*max(x-rim,0)
                    verts.append([sign*x,y,z])
                    if t in (0,1):verts.append([sign*x,y,4.2])
            o=dict(o,vertices=verts)
        out.append(o)
    return out
