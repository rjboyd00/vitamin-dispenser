"""Add the flat slide to the new-start study after seeing its two-turn throughput."""
from challenge_261230_0145 import *

def trial(c,*args):
    cls=Transfer if c['stop']=='free' else RetryRail
    return Unified(cls(c,*args))

if __name__=='__main__':
    experiment('flat',[case(p,'flat',g) for p in FRESH for g in (None,.9)],range(7201,7205),2,trial,5)
