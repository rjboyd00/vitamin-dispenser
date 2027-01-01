from trough_261230_1538 import *
from channel_261230_1533 import cases
FAST=[k for k in cases if k.startswith('vfast')]
SLOW=[k for k in cases if k.startswith('vslow')]
if __name__=='__main__':
    sweep('vtrial',FAST+SLOW,POSES,workers=6)
    sweep('vextra',FAST+SLOW,NEWPOSES,us=12.5,workers=6)
