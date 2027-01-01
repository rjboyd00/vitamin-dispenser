"""Main fixed design panel against the same 72 new piles."""
from feed_261230_1530 import *
GAPS=['mm12','mm28','mm44','mm60','mm72']
ARMS=['reference','steep','compact','free55','air12','locked','bare',*GAPS]
if __name__=='__main__':
    assert len(TEST)==72 and len({p['signature'] for p in ARCHIVE+TEST})==168
    batch('confirm',jobs(ARMS,TEST,us=12.5,n=5),workers=12)
