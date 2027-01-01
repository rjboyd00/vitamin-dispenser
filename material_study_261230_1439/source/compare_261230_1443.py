"""Fixed comparisons using the 144 held-out starts, with the motor clock unchanged."""
from combinations_261230_1442 import *
from dataclasses import replace
ALL=EVERY
DRUM='678'
LOW=(.40,.30,8000,.008)
def choices():
    return {
      'reference':Setting(),
      'all_damped':setting(ALL,LOW),
      'all_grippy':setting(ALL,CASES['grip']),
      'all_elastic':setting(ALL,CASES['elastic']),
      'drum_damped':setting(DRUM,LOW),
      'drum_elastic':setting(DRUM,CASES['elastic']),
      'drum_smooth':setting(DRUM,FACE),
      'drum_mild':setting(DRUM,MILD),
      'throat_elastic':setting('5',CASES['elastic']),
    }
def trials(group,packs,steps,n=2,design=BASE):
    # Interleave by starting pile, with all treatment arms sharing the stored positions.
    return [(design,p,key,replace(s,us=u,cycles=n)) for u in steps for p in packs for key,s in group.items()]
if __name__=='__main__':
    assert len(HOLD)==144 and len({p['signature'] for p in SCREEN+HOLD})==192
    batch('compare',trials(choices(),HOLD,[25,12.5]),workers=11)
