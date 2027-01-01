"""Resolve a ranking reversal with a smaller step, without changing the motor clock."""
from confirmation_261230_1114 import fresh
from model_261230_1112 import *
if __name__=='__main__':
    packs=fresh()
    batch('refinement',[(k,p,'fresh',Setting(us=5)) for p in packs for k in ('G140-L04','G140')],workers=7)
