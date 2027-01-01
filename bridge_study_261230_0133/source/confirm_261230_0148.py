"""Recheck the higher cover on the remaining fills and run consecutive commands on new piles."""
from hood_261230_0147 import *
if __name__=='__main__':
    experiment('taller',[hood(p,'tall') for p in FRESH],[*range(7105,7109),*range(7201,7205)],2,Transfer,13)
    experiment('long',[c for p in FRESH for c in (case(p),hood(p,'tall'),case(p,'flat'))],range(7301,7304),5,Transfer,13)
