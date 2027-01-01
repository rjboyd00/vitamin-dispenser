"""Direct matched step refinement of the three end feeds on 24 initial piles."""
from hood_261230_0147 import *
if __name__=='__main__':
    cases=[dict(c,step=.000125) for p in FRESH for c in (case(p,'flat'),case(p),hood(p,'tall'))]
    experiment('resolution',cases,range(7101,7105),2,Transfer,9)
