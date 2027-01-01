"""Same 12-layout stress checks for both alternative 12 mm openings."""
from families_261231_1232 import *
if __name__=='__main__':
    batch('smallfine',jobs([SLIM,SIDE],SENS1,OFF,5,8),workers=4)
    batch('smallsoft',jobs([SLIM,SIDE],SENS1,ALT,12.5,8),workers=4)
