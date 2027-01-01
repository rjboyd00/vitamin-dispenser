"""Combine only local changes, keeping the drum and the timing fixed."""
from screen_261231_0019 import *
MOTORS={'six':(6,1.6),'ten':(10,2.4),'twelve':(12,2.4),'small':(13,1.65),'middle':(11,2.1)}
PROFILES={
 'level': Entry(boost=2.0),
 'drop': Entry(boost=2.7,drop=3.5),
 'keys': Entry(boost=2.0,bevel=1.8),
 'cap': Entry(hood=6.0),
 'neat': Entry(boost=1.5,drop=3.2,hood=5.5),
 'arc': Entry(boost=2.5,drop=3.2,bevel=1.8,hood=3.5),
 'sides':Entry(boost=2,drop=3.2,guide=10),
 'soft':Entry(boost=2.2,drop=3.2,flare=28)
}
GROUP=[variant(m+'_'+k,BASELINE,v,hz=f,ry=r,rz=r) for m,(f,r) in MOTORS.items() for k,v in PROFILES.items()]
if __name__=='__main__':batch('combined',jobs(GROUP,TEST[24:36],law=OFF,us=25,n=3),workers=14)
