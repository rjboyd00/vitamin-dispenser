"""Geometry held constant at the last nine millimeters for this first screen."""
from feed_261230_1530 import *
from channel_261230_1533 import cases
BASELINE='vslow15'
SHAKE='low23'
OFF='low23_quiet'
def put(name,**params):
    cases[name]=replace(cases[BASELINE],**params)
    return name
ARMS=[BASELINE]
for h,r in [(9,1.6),(11,1.6),(13,1.6),(15,1.6),(10,2.4),(12,2.4),(14,2.4)]:
    for name,z,teeth,relief,stagger in [('full',11,5,2.7,0),('low',5,5,2.7,.5),('fine',5,5,1.5,0),('smooth',5,1,0,0)]:
        ARMS.append(put(f'{name}_{h}_{round(r*10)}',rise=z,teeth=teeth,relief=relief,stagger=stagger,hz=h,ry=r,rz=r))
if __name__=='__main__':
    build()
    batch('drive',jobs(ARMS,TEST[:12],law=OFF,us=25,n=3),workers=13)
