from tune_261231_0109 import *
SHORT=[REF,'r_sync14',CAND,'t_6_20','t_7_20','t_8_12','t_8_27','t_7_34','t_early','t_round','t_reverse','t_tent','t_7_120deg','t_lag25','t_gap36','t_oval','r_short']
if __name__=='__main__':
    batch('spacing',jobs(SHORT,LARGE[24:],OFF,25,3),workers=12)
