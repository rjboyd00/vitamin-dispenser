"""Four fixed alternatives on identical unseen starts. Use the previous inlet and no applied shaking."""
from spacing_261231_0109 import *
SYNC='r_sync14'
FINE='t_7_20'
FINALISTS=[REF,SYNC,CAND,FINE]
PACK=json.loads((ROOT/'input/rail_fills_261231_0101.json').read_text())['packs']
NEW=[p for p in PACK if p['drum']=='H24']
assert len(NEW)==72 and len({p['signature'] for p in NEW+OLDER+LARGE})==132
SENS=[p for p in NEW if p['seed']<=155404]
assert len(SENS)==24
ALT='all_smooth_quiet'
if __name__=='__main__':
    batch('verify',jobs(FINALISTS,NEW,OFF,12.5,5),workers=13)
    batch('refine',jobs(FINALISTS,SENS,OFF,5,5),workers=13)
    batch('friction',jobs(FINALISTS,SENS,ALT,12.5,5),workers=13)
