"""Five-turn promotion on 36 piles excluded from all the new three-turn screens."""
from combine_261231_0020 import *
SHORTLIST=['old_rise','six_arc','quick_low','quick_guide','ten_cap','small_arc','small_soft','twelve_neat','middle_arc']
QUAL=TEST[36:]
if __name__=='__main__':
    batch('qualify',jobs(SHORTLIST,QUAL,law=OFF,us=12.5,n=5),workers=14)
