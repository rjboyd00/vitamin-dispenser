"""Extra finalist checks from the last two screens, using the same 48 layouts."""
from check_261231_1232 import *
SLIM='vee12_low2_r80_z45'
SIDE='side12_low2_r45_z45'
if __name__=='__main__':
    checklist([SLIM,SIDE])
    batch('extras',jobs([SLIM,SIDE],VALID,OFF,12.5,8),workers=4)
