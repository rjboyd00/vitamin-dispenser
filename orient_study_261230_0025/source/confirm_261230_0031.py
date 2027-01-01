"""New piles, reduced integration step, and a widened cup lip at release."""
from spacing_261230_0029 import *
from loading_261230_0027 import Wheel
from itertools import product

class LipWheel(Wheel):
    def box(self,x,y,z,dx,dy,dz,*args):
        if abs(y)==14.9 and z==54 and dx==20 and dy==3:
            dy=14.9-self.c.get('lip_mm',23.8)/2 if 'lip_mm' in self.c else dy
        super().box(x,y,z,dx,dy,dz,*args)
class LipTrial(Oscillation):
    geometry=LipWheel
    def shift(self,goal,dur):
        assert 'lip_mm' not in self.cfg
        super().shift(goal,dur)

def settings():
    w,h=best()
    ret=[]
    for p in ['BH1','BE1','BJ1','size00','oil']:
        base=design(p,'track','cradle')
        alt=track(p,w,h)
        for name,c in [('nominal',base),('revised',alt)]:
            ret.append(dict(c,name=name))
            ret.append(dict(c,name=name+'_wide',lip_mm=27.6))
        for k in ['fixed','YZ']:
            c=design(p,'track','cradle',k)
            if k=='YZ':ret.append(dict(c,name='combined'))
            ret.append(dict(c,name='fine_'+k,step=.000125))
    return ret
if __name__=='__main__':
    experiment('confirm',settings(),range(6401,6405),2,LipTrial,7)
