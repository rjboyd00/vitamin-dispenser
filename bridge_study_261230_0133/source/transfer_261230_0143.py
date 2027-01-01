"""Second block, controlled for the new approach direction. Same high-friction lifting shoe."""
from rail_261230_0142 import *
class RaisedSlide(Slide,HoistWheel):pass
class Transfer(RailTrial,HoistTrial):
    geometry=RaisedSlide

def case(p,k='roof',grip=None):
    c=rail(p,k)
    if grip is not None:
        m=plan(p,'still','hoist',grip)
        c.update(name=k+'.hoist',tools=m['tools'],stop='hoist')
    return c

if __name__=='__main__':
    cases=[c for p in FRESH for c in [case(p,'flat'),case(p,'vee'),case(p),case(p,grip=.9)]]
    experiment('transfer',cases,range(7105,7109),2,Transfer,9)
