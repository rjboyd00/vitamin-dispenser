"""Isolate polarity, tooth height, uphill grade, and number of pitches."""
from rails_261231_0101 import *
BACK=[REF]
for n in (3,4,5,6,8):
    for h in (1.2,2.7,4.2):
        BACK.append(rail(f'down_{n}_{int(h*10)}',teeth=n,relief=-h))
for rise in (2,5,8,14):
    for h in (2.7,1.2,-2.7,0):
        BACK.append(rail(f'grade_{rise}_{round(h*10)}',teeth=5 if h else 1,relief=h,rise=rise))
for gap in (1.2,4.4,6.0):
    for h in (2.7,-2.7):
        BACK.append(rail(f'gap_{round(gap*10)}_{round(h*10)}',relief=h,gap=-gap))
if __name__=='__main__':batch('slope',jobs(BACK,LARGE[:12],OFF,25,3),workers=13)
