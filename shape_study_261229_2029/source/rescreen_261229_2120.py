"""Repeat all exploratory first turns with individual collision-warning logging."""
from checked_261229_2032 import run,design,ARMS,PILLS
if __name__=='__main__':
    run([[design(p,a) for a in ARMS] for p in PILLS],range(1101,1113),1,'rescreen',8)
