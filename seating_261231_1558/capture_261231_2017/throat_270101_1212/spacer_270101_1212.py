"""End stop above the two jaws of the unchanged line-wing drum. Units in mm."""
from pathlib import Path
import sys
home=Path(__file__).resolve().parent
sys.path[:0]=[str(home.parents[1]/'flow'),str(home.parents[1]/'discharge_261231_1933')]
from plan_261231_1622 import *
from odd_261231_1933 import extras

class Cases:
    def __init__(self):
        self.base=catalog()
        self.cases=self.base.cases.copy()
        self.additional={}
        for e in extras():
            i=len(self.cases)
            verts=e['v'][:,[0,2,1]]*[1,-1,1]
            self.additional[i]=verts
            self.cases.append(dict(id=i,case_id=i,length_mm=np.ptp(verts[:,2]),width_mm=np.ptp(verts[:,0]),
                    thickness_mm=np.ptp(verts[:,1]),shape=e["shape"],mass_g=e["mass_g"],label=e["label"]))
    def vertices(self,i):
        return self.additional[i] if i in self.additional else self.base.vertices(i)
lib=Cases()

class Block(Scene):
    def __init__(self,i,load,variant,us):
        self.variant=variant
        super().__init__(baseline,[lib.cases[i]]*{'pile':5,'last2':2,'solo':1}[load],lib,us*1e-6)
    def track(self):
        super().track()
        self.face=-12.375+float(self.cases[0]['length_mm'])+1.20
        self.space=12.375-self.face
        if self.variant!='stock':
            if self.space<1.2:raise ValueError('Insufficient space for a 1.2 mm stop')
            for z0,z1,w0,w1 in [(25.45,37.,4.575,4.575),(37.,52.,4.575,15.70)]:
                v=[[s*w,y,z]for y in (self.face,12.375) for s in (-1,1) for z,w in [(z0,w0),(z1,w1)]]
                self.static.append(self.hull(v))

def make(i,load,variant,us):
    assert variant in ('stock','spacer')
    return Block(i,load,variant,us)
