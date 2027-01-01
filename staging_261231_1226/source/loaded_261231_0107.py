"""Loaded screen, and independent effect of opening the lower neck."""
from skew_261231_0105 import *
def flush(arm):
    name=variant(arm+'_flush',arm,ENTRY)
    OPEN.add(name)
    if arm in CAPS:CAPS[name]=CAPS[arm]
    return name
FREF=flush(REF)
SURVEY=[REF,'r_step_4_27','r_early_5','r_step_8_12','r_sync14','r_grade_5_27','r_down_5_27',
        'r_b115_h6_f18_p1','r_b70_h3_f12_p-1','r_b90_h3_f12_p-1','r_b115_h3_f12_p1',
        'r_b70_h3_f15_p-1','r_b90_h3_f15_p-1','r_b115_h3_f15_p1','r_b160_h3_f15_p1',
        'r_b90_h3_f18_p1','r_b90_h3_f18_p-1','r_b115_h3_f18_p1','r_b115_h3_f18_p-1',
        'r_b115_h6_f15_p1','r_b160_h11_f12_p1']
assert set(SURVEY)<=set(UNIQUE+TILT)
if __name__=='__main__':
    batch('throat',jobs([REF,FREF],OLDER,OFF,12.5,5),workers=13)
    batch('loaded',jobs(SURVEY,LARGE[12:24],OFF,25,3),workers=13)
