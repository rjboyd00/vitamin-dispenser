"""The same 24 starts as bulk, with the standard shaker. Three commands."""
from vee_261230_1543 import *
if __name__=='__main__':
    batch('vbulk',jobs(FAST+SLOW,ARCHIVE[60:84],us=25,n=3),workers=8)
