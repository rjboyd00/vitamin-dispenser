"""Fixed transfer from the last tread to the open drum. Distances in millimeters."""
from dataclasses import dataclass,replace
from channel_261230_1533 import piece,plate,cases
@dataclass(frozen=True)
class Entry:
    drop:float=1.98         # fall along the fixed nine-millimeter toe
    boost:float=0.          # vertical offset of both rows, including outer lands
    bank:float=1.2         # slope of the side banks on that toe
    flat:float=1.8         # half width of its level central strip
    bevel:float=0.         # each side, at throat entrance
    run:float=6.           # length over which entrance contracts again
    flare:float=37.        # height where vertical throat walls start opening out
    guide:float=0.         # upstream half opening of additional side guides
    hood:float=0.          # lower only the cover downstream of -30
    def apply(self,dr,parts):
        lip=-12.675 if dr=='H24' else -11.775
        toe=lip-9
        w=4.875 if dr=='H24' else 4.425
        out=[]
        for p in parts:
            i=p['id']
            if (self.drop,self.bank,self.flat)!=(1.98,1.2,1.8) and i in (62,63,64):
                def floor(y):return 24+self.drop*(lip-y)/9
                if i==62:
                    out.append(plate(62,'exit',-16,16,toe,lip,23,lambda x,y:floor(y)))
                else:
                    s=1 if i==64 else -1
                    out.append(piece(i,p['role'],[[s*x,y,floor(y)+h] for y in (toe,lip)
                      for x,h in [(self.flat,0),(16,0),(16,self.bank*(16-self.flat))]]))
            elif (self.bevel or self.flare!=37) and i in (69,70,95,96):
                sign=1 if i>=95 else -1
                bottom=min(t[2] for t in p['vertices'])
                zs=[(bottom,w),(self.flare,w)] if i in (69,95) else [(self.flare,w),(52,16)]
                sections=[(lip,self.bevel),(-lip,0)]
                if self.bevel:sections.insert(1,(lip+self.run,0))
                verts=[[sign*x,y,z] for y,b in sections for z,u in zs for x in (u+b,31)]
                out.append(piece(i,p['role'],verts))
            elif self.hood and i in (66,67):
                out.append(dict(p,vertices=[[x,y,z-(self.hood*min(1.,(y+30)/(toe+30)) if z<70 else 0)]
                                          for x,y,z in p['vertices']]))
            else:out.append(p)
        if self.guide:
            for side,k in [(-1,63),(1,64)]:
                out.append(piece(k,'cheek',[[side*x,y,z] for y,inner in [(toe,self.guide),(lip,w+self.bevel)]
                      for x in (inner,16) for z in (24,49)]))
        return out
REG={}
def variant(name,base,entry,**changes):
    assert name not in cases and name not in REG
    REG[name]=entry
    cases[name]=replace(cases[base],datum_offset=entry.boost,**changes)
    return name
def transfer(name,dr,parts):
    return REG[name].apply(dr,parts) if name in REG else parts
