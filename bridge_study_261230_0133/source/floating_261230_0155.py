"""Keep load on the hood, allow it to ride on capsules within the available travel."""
from moving_261230_0155 import *

class Floating(LiftTrial):
    def radial(self):
        r=super().radial()
        self.lock_failed=not -.20<=self.d.qpos[1]<=6
        return r
    def extra(self):
        assert self.peak_q[0]<9.9 # cap above slab is 10 mm away
        return super().extra()
def variant(p,k,stroke):
    c=lifting(p,k)
    c['name']+='.'+str(stroke)
    c['tools'][0]['stroke']=stroke
    return c
if __name__=='__main__':
    experiment('floating',[variant(p,k,v) for p in FRESH for k in ('roof','tall') for v in (2.5,4.5)],range(7301,7304),5,Floating,13)
