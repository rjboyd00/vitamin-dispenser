"""Pinch gently from the side, then raise that shoe as a separate motion."""
from active_261230_0134 import *
from tally_261230_0135 import load,count,collect

def plan(p,a='rake',b='hoist',grip=.90,**options):
    if b!='hoist':return setup(p,a,b,**options)
    c=setup(p,a,'brake',**options)
    c['tools'][1].update(mu=grip,lift=1.8,vertical_limit=.25)
    c.update(name=a+'.hoist',stop=b)
    return c

class HoistWheel(ActiveWheel):
    def drive(self):
        super().drive()
        if self.c['stop']!='hoist':return
        k,=[i for i,s in enumerate(self.g) if '<body name="pin"' in s]
        self.g[k]=self.g[k].replace('<inertial','<joint name="up" type="slide" axis="0 0 1"/><inertial')

class HoistTrial(ActiveTrial):
    geometry=HoistWheel
    def reset_cycle(self):
        super().reset_cycle()
        self.hoist=self.cfg['stop']=='hoist'
        self.vert_max=self.vert_cap=0.
    def shake(self,goal):
        super().shake(goal)
        if self.hoist and self.drive_on:
            t=-1 if self.dwell0 is None else self.d.time-self.dwell0
            f=ease((t-.46)/.082) if self.released is None else 1-ease((self.d.time-self.released-.085)/.08)
            g=self.tools[1]
            cap=g['vertical_limit']*1e6
            force=2.e6*(g['lift']*f-self.d.qpos[3])-6325*self.d.qvel[3]
            self.d.qfrc_applied[3]=min(cap,max(-cap,force))
            self.vert_max=max(self.vert_max,float(self.d.qpos[3]))
            if abs(force)>=cap:self.vert_cap+=self.dt
    def radial(self):
        r=super().radial()
        r.update(lift_at_close=round(float(self.d.qpos[3]),4) if self.hoist else 0.)
        return r
    def extra(self):
        return dict(super().extra(),lift_travel=round(self.vert_max,4),lift_cap_ms=round(self.vert_cap*1000,3),
                    lift_end=round(float(self.d.qpos[3]),4) if self.hoist else 0.)

if __name__=='__main__':
    cases=[plan(p,a) for p in SCREEN for a in ['still','rake']]
    experiment('hoist',cases,range(6201,6207),2,HoistTrial,12)
