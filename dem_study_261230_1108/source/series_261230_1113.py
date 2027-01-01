"""Matched factorial comparison. Choose contacts before scoring the dispenser."""
from model_261230_1112 import *
from dataclasses import replace
from random import Random
import sys

CHOICES=['G140-L04','G140','low','low-L04']
STEPS=[50,25,12.5]
VARIATIONS={'immediate':dict(ramp=0.),'low_drag':dict(wall=.18),'high_drag':dict(wall=.45),
        'film_stress':dict(wall=.60),'slick_pair':dict(pair=.15),'rough_pair':dict(pair=.50),
        'low_roll':dict(roll=.004),'high_roll':dict(roll=.013),'no_roll':dict(roll=0.),
        'low_bounce':dict(rebound=.40),'high_bounce':dict(rebound=.90),
        'soft':dict(k=4000),'stiff':dict(k=16000),'half_shake':dict(shake=.95)}
def tasks(tag):
    if tag=='primary':
        return [(k,p,'nominal',Setting(us=u)) for k in CHOICES for u in STEPS for p in PACKS]
    if tag=='properties':
        return [(CHOICES[0],p,c,Setting(**kw)) for c,kw in VARIATIONS.items() for p in PACKS]
    raise ValueError(tag)
if __name__=='__main__':
    for tag in sys.argv[1:]:
        batch(tag,tasks(tag),workers=9)
