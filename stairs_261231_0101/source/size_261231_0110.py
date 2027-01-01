"""Diagnostic only. Shrink one dimension at a time on the same centers and axes.
All test objects retain the original mass, bottle, rail, drum, and contact laws.
Report only supply below z=88 at FIRST closure. The drum would be mismatched.
"""
from verification_261231_0109 import *
SCALES={'short':(.9,1.),'slim':(1.,.9),'both':(.9,.9)}
def reduce(p,which):
    name=p['pill']+'_'+which
    cfg=DATA['configs'][BASE][p['pill']]
    l,d=SCALES[which]
    DATA['configs'][BASE][name]=dict(cfg,pill=name,length=cfg['length']*l,diameter=cfg['diameter']*d)
    return dict(p,pill=name)
def experiments():
    return jobs([REF],[reduce(p,w) for p in NEW for w in SCALES],OFF,12.5,1)
if __name__=='__main__':
    batch('dimensions',experiments(),workers=5)
