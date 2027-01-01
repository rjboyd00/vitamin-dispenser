"""Final matched, previously unused four seed blocks. Same slotted wings in all arms."""
from families_261231_1232 import *
SHORTCAM=pulse('vee',12,.8,16)
STATIC=add('still12',Shelf('vee',12,moving=0))
RETEST=[p for p in RESERVE if p['seed']>=155509]
assert len(RETEST)==24 and not {p['signature'] for p in RETEST}&{p['signature'] for p in VALID}
if __name__=='__main__':
    checklist([STATIC,SHORTCAM,SLIM])
    batch('passive',jobs([STATIC,SHORTCAM,SLIM],RETEST,OFF,12.5,8),workers=6)
