"""Pair the chosen option with the same initial states as the all-model 6 mm reference."""
from sweep_261231_1738 import *
if __name__=='__main__':
    screen(HERE/datetime.now().strftime('selected_%y%m%d_%H%M.csv.gz'),range(len(lib.cases)),3,340200000,[8],
           dict(angle=23,shoe=.54),dict(load=.10,draw=.11),workers=4)
