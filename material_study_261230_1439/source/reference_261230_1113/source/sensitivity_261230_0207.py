"""Controlled perturbations. Vary the simulator and operating assumptions one at a time."""
from verify_261230_0206 import *
class Sensitivity(Transfer):
    def __init__(self,c,*args):
        super().__init__(c,*args)
        if c['change']=='roll':
            self.m.geom_condim[:]=6
            self.m.geom_friction[:,1:]=[.02,.015]
            mj.mj_forward(self.m,self.d)

def change(p,k,v):
    c=shape(p,k)
    c.update(name=k+'.'+v,change=v,base=k)
    if v=='fine':c['step']=.000125
    if v=='dry':c['mu']=.45
    if v=='slick':c['mu']=.18
    if v=='low':c['fill']=6
    if v=='quiet':c['shake']=.95
    if v=='tight':
        c['lane']-=.40
        c['roof_path'][-1][0]=-c['lane']/2
        for a in c['roof_path']:a[1]-=.25
        for wall in ('left','right'):
            for point in c[wall][:2]:point[0]+= .15 if wall=='left' else -.15
    return c
TESTS=['fine','dry','slick','low','quiet','tight','roll']
if __name__=='__main__':
    # Nominal observations for these exact seeds already exist in verify.
    cases=[change(p,k,v) for k in ['G140','low-L04','G140-L04','low'] for p in FRESH for v in TESTS]
    experiment('sensitivity',cases,[8601,8602],2,Sensitivity,13)
