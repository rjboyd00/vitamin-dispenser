from loaded_261231_0107 import *
CAND='r_b115_h6_f18_p1'
FCAND=flush(CAND)
if __name__=='__main__':
    batch('focus',jobs([CAND,FCAND],OLDER,OFF,12.5,5),workers=9)
