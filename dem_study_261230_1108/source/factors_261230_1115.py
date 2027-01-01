"""Balanced contact-parameter test on a fixed subset of the new starts, plus an initialization control."""
from confirmation_261230_1114 import fresh
from model_261230_1112 import *
from itertools import product

def suite():
    # Four prespecified seeds across all twelve profiles. Use the same set in every cell.
    packs=[p for p in fresh() if p['seed']<=97504]
    assert len(packs)==48
    out=[]
    for u in (25,12.5):
        for w,r,e in product((.31,.43),(.004,.013),(.4,.9)):
            s=Setting(us=u,wall=w,roll=r,rebound=e)
            out.extend(('G140-L04',p,'corner',s) for p in packs)
        for label,settings in [('direct',dict(ramp=0)),('long_ramp',dict(ramp=.03)),
                      ('phase',dict(phase=.01)),('midpoint',dict(wall=.37,roll=.0085,rebound=.70))]:
            out.extend(('G140-L04',p,label,Setting(us=u,**settings)) for p in packs)
    return out
if __name__=='__main__':batch('factorial',suite(),workers=9)
