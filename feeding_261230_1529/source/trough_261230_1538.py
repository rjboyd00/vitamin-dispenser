from solo_261230_1536 import *
G=['raise12','raise28','raise44','raise60','raise72']
PANEL=G+['raise_lock','raise_slow','raise_mid','raise_flip','raise_smooth','raise_straight','raise_reverse','raise_up','raise_full','raise_wide']
POSES=[(0,0),(30,-.8),(-45,1.4),(70,-1.4),(90,.8)]
NEWPOSES=[(10,.7),(-35,-1.5),(55,1.1),(-80,.3)]
if __name__=='__main__':
    sweep('trough',PANEL,POSES,workers=5)
    sweep('repeat',G+['raise_mid','raise_smooth','raise_lock','raise_slow','raise_full'],NEWPOSES,us=12.5,workers=5)
