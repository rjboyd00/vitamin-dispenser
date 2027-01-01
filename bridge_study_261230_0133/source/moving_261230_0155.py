"""Two short lifts of the sloping hood over the V, using a force-limited vertical guide."""
from hood_261230_0147 import *
class LiftCover(Slide):
    def funnel(self):
        self.cover=[]
        super().funnel()
        assert len(self.cover)==2
    def hull(self,points):
        if max(v[2] for v in points)==88 and min(v[1] for v in points)>=-40 and max(v[1] for v in points)<0:
            # Keep the top of the moving slab within a 10 mm recess under the ceiling.
            super().hull([(x,y,min(78,z)) for x,y,z in points])
            self.cover.append(self.g.pop())
        else:super().hull(points)
    def drive(self):
        super().drive()
        assert self.g[-2].startswith('</body><body name="arm"')
        self.g[-2:]=['</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="5" diaginertia="900 900 900"/>',
                    self.cover[0].replace('<geom ','<geom name="arm" '),self.cover[1].replace('<geom ','<geom name="roof_tip" '),
                    '</body><body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body>']
class LiftTrial(RailTrial):
    geometry=LiftCover
    def __init__(self,c,*args):
        super().__init__(c,*args)
        self.ids=[self.m.geom('arm').id,self.m.geom('roof_tip').id]
    def observe_tools(self,close):
        self.ids[1]=-1
        super().observe_tools(close)
        self.ids[1]=self.m.geom('roof_tip').id
        ct=self.d.contact
        ix=(ct.geom[:,0]==self.ids[1])|(ct.geom[:,1]==self.ids[1])
        if ix.any():
            self.max_gate_overlap=max(self.max_gate_overlap,-float(ct.dist[ix].min()))
            loads=self.d.efc_force[ct.efc_address[ix]]*1e-6
            self.peak_load[0]=max(self.peak_load[0],float(sum(loads)))
    def extra(self):
        r=super().extra()
        r['ramp_contact_ms']=r.pop('ag_contact_ms')
        r['max_segment_N']=r.pop('ag_N')
        return r

def lifting(p,k):
    c=case(p) if k=='roof' else hood(p,'tall')
    c.update(name=c['name']+'.moving',agitator='moving_cover',tools=[dict(stroke=4.5,limit=.18,axis=[0,0,1]),None])
    return c

if __name__=='__main__':
    experiment('pulse',[lifting(p,k) for p in FRESH for k in ('roof','tall')],range(7301,7304),5,LiftTrial,13)
