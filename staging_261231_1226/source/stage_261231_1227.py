"""Reservoir geometry. x transverse, y toward the drum, z vertical. Distances in mm."""
from port_261231_0112 import *
from channel_261230_1533 import plate
@dataclass(frozen=True)
class Shelf:
    form:str
    gap:float=0
    bottom:float=45
    slope:float=.67
    moving:int=1
    throat:int=30
    def parts(self):
        g,z,m=self.gap,self.bottom,self.moving
        x=15.45
        a,b=-69.95,-43.25
        if self.form=='none':return []
        if self.form=='vee':
            return [plate(130+i,'vee_wing',s*g/2,s*x,a,b,z,lambda u,v:z+3+self.slope*(abs(u)-g/2),m)
                    for i,s in enumerate([-1,1])]
        if self.form=='side':
            edge=g-16
            return [plate(130,'side_shelf',edge,x,a,b,z,lambda u,v:z+3+self.slope*(u-edge),m)]
        if self.form=='front':
            edge=-73.2+g
            return [plate(130,'front_shelf',-x,x,edge,b,z,lambda u,v:z+3+self.slope*(v-edge),m)]
        if self.form=='rear':
            edge=-40-g
            return [plate(130,'rear_shelf',-x,x,a,edge,z,lambda u,v:z+3+self.slope*(edge-v),m)]
        if self.form=='tent':
            return [piece(130,'splitter',[[u,y,w] for y in (a,b) for u,w in [(-16+g,z),(16-g,z),(0,z+3+self.slope*(16-g))]],m)]
        raise KeyError(self)
from channel_261230_1533 import piece
STAGES={}
def add(name,spec,base=CAND,**kw):
    assert name not in STAGES
    name=variant(name,base,ENTRY,**kw)
    STAGES[name]=spec
    return name
prior=rails.reshape
def remodel(name,drum,parts):
    if name not in STAGES:return prior(name,drum,parts)
    assert drum=='H24'
    cfg=STAGES[name]
    if cfg.throat==30:parts=[widen(o) for o in parts]
    elif cfg.throat!=23.8:raise ValueError(cfg.throat)
    return parts+cfg.parts()
rails.reshape=remodel
BARE=add('inclined30',Shelf('none'))
FIRST=[CAND,BARE,WIDE]
for f,widths in [('vee',[11,15,19]),('side',[12,16,20]),('front',[13,16,20]),('rear',[13,16,20]),('tent',[10,12])]:
    for width in widths:
        for active in [0,1]:
            FIRST.append(add(f'{f}{width}_{"link" if active else "fixed"}',Shelf(f,width,moving=active)))
DEV=NEW[:12]
def checklist(names):
    for a in names:
        if a not in STAGES:continue
        parts=shape(a,'H24')
        for p in parts:
            if p['id']<130:continue
            v=np.array(p['vertices'])
            k=cases[a]
            r=np.array([0,k.ry,k.rz])*int(bool(p['move']))
            assert ((v.min(0)-r)>[-16,-73.2,35]).all() and ((v.max(0)+r)<[16,-40,87.75]).all(),a
if __name__=='__main__':
    checklist(FIRST)
    batch('screen',jobs(FIRST,DEV,OFF,25,3),workers=13)
