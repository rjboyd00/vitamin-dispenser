"""Complete the five-chute comparison on the same cradle and the two benchmark pockets on three inlets."""
from compare_261230_0028 import *
def extras():
    fixed=[(way,'cradle','fixed') for way in ('direct','shelf','track','ledge','relief')]
    fixed.extend((way,'standard','fixed') for way in ('direct','shelf','track'))
    return [v for v in fixed if v not in arms()]
if __name__=='__main__':
    print(extras(),flush=True)
    experiment('matches',[design(p,a,b,m) for p in PANEL for a,b,m in extras()],range(6201,6207),2,Oscillation,5)
