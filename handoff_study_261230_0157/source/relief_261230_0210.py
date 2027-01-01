"""A moving center strip can rise between two stationary shoulders without crossing the V banks."""
from verify_261230_0206 import *
from contact_261229_2305 import vec
class SplitCover(TransferSlide):
    def funnel(self):
        self.cap=[]
        super().funnel()
        assert len(self.cap)==3
    def hull(self,pts):
        c=self.c
        if max(p[2] for p in pts)==88 and min(p[1] for p in pts)>=-40 and max(p[1] for p in pts)<0:
            # Three facets joined along Y. Relief at lateral edges with 0.35 mm running gap.
            for k in (-1,1):
                super().hull([(k*(8.85 if x<0 else 16.),y,z) for x,y,z in pts])
            super().hull([(math.copysign(8.5,x),y,min(z,78)) for x,y,z in pts])
            self.cap.append(self.g.pop())
        else:super().hull(pts)
    def drive(self):
        super().drive()
        assert self.g[-2].startswith('</body><body name="arm"')
        self.g[-2:]=['</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="5" diaginertia="900 900 900"/>',
           *[q.replace('<geom ',f'<geom name="{name}" ') for name,q in zip(['arm','middle','tip'],self.cap)],
           '</body><body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body>']

class Floating(Transfer):
    geometry=SplitCover
    def __init__(self,c,*args):
        super().__init__(c,*args)
        self.roof_geoms=[self.m.geom(n).id for n in ['arm','middle','tip']]
        self.ids=[-1,-1]
    def reset_cycle(self):
        super().reset_cycle()
        self.low=0.
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        self.low=min(self.low,float(self.d.qpos[1]))
        return tq
    def observe_tools(self,close):
        super().observe_tools(close)
        ct=self.d.contact
        g=ct.geom
        ix=((g[:,0]>=self.roof_geoms[0])&(g[:,0]<=self.roof_geoms[-1]))|((g[:,1]>=self.roof_geoms[0])&(g[:,1]<=self.roof_geoms[-1]))
        if ix.any():
            self.max_gate_overlap=max(self.max_gate_overlap,-float(ct.dist[ix].min()))
            loads=self.d.efc_force[ct.efc_address[ix]]*1e-6
            self.peak_load[0]=max(self.peak_load[0],float(sum(loads)))
            self.touch_ms[0]+=int(loads.sum()>.002)
    def radial(self):
        r=super().radial()
        self.lock_failed=not -.20<=self.d.qpos[1]<=6.
        return r
    def extra(self):
        c=self.cfg
        bank_clear=c['gap_z']-c['bank']*(8.5-c['flat_half'])+self.low
        assert bank_clear>1 and self.peak_q[0]<9.9
        return dict(super().extra(),minimum_bank_clearance=round(bank_clear,4),minimum_lift=round(self.low,4))

def moving(p,stroke):
    c=shape(p,'G140-L04')
    c.update(name=f'float{stroke}',agitator='split_hood',tools=[dict(axis=[0,0,1],stroke=stroke,limit=.18),None])
    return c
if __name__=='__main__':
    experiment('relief',[moving(p,a) for p in [*FRESH,*EXTRA] for a in [0.,2.5]],range(8601,8605),5,Floating,12)
