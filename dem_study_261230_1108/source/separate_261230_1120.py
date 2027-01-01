"""Separate the nominal restitution for contacts with hardware and with other capsules."""
from model_261230_1112 import *
from confirmation_261230_1114 import fresh
import model_261230_1112 as engine
from itertools import product

@dataclass(frozen=True)
class Separate(Setting):
    capsule_e:float=.65
    def header(self,*args,**kwargs):
        return super().header(*args,**kwargs).strip()+' '+text([damping(self.capsule_e)])

def compile_split():
    engine.BIN=ROOT/'build/separate_261230_1120'
    engine.BIN.parent.mkdir(exist_ok=True)
    # Build directly from the corrected version. Change only the pair damping coefficient.
    h=(ROOT/'source/contacts_261230_1119.hpp').read_text().replace('#pragma once','')
    code=(ROOT/'source/dispenser_261230_1119.cpp').read_text()
    for before,after in [('side,phase;', 'side,phase,pairZ;'),('>>side>>phase;', '>>side>>phase>>pairZ;'),
            ('-2*p.zeta*scale*vn','-2*(pair?p.pairZ:p.zeta)*scale*vn')]:
        assert h.count(before)==1
        h=h.replace(before,after)
    src=code.replace('#include "contacts_261230_1119.hpp"',h)
    subprocess.run(['c++','-x','c++','-std=c++17','-O3','-Wall','-Wextra','-','-o',str(engine.BIN)],input=src,text=True,check=True)

if __name__=='__main__':
    compile_split()
    packs=[p for p in fresh() if p['seed']<=97504]
    levels=(.40,.65,.90)
    jobs=[('G140-L04',p,'separate',Separate(us=u,rebound=w,capsule_e=e))
          for u,w,e in product((25,12.5),levels,levels) for p in packs]
    batch('separate',jobs,workers=7)
