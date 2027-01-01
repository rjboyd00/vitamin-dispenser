"""Test if a slightly taller tunnel or longer taper keeps alignment with fewer empty turns."""
from transfer_261230_0143 import *

def hood(p,k):
    c=case(p)
    h=c['lane']/2
    if k=='tall':path=[(-40,21),(-30,15.5),(-h,15.5)]
    elif k=='bell':path=[(-40,28),(-20,13.5),(-h,13.5)]
    else:raise ValueError(k)
    c.update(name='roof.'+k,roof_path=path)
    return c

if __name__=='__main__':
    experiment('hood',[hood(p,k) for p in FRESH for k in ('tall','bell')],range(7101,7105),2,Transfer,7)
