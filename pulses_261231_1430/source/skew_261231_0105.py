"""Incline the ellipse in the plane of feed, including the zero-minor-axis control."""
from solo_261231_0104 import *
TILT=[REF]
for rise in (3,6,11):
    for f,d in [(12,2.4),(15,1.6),(18,1.25)]:
        for beta in (40,70,90,115,160,180):
            for ph in (1,-1):
                TILT.append(rail(f'b{beta}_h{rise}_f{f}_p{ph}',rise=rise,phase=ph,hz=f,ry=2.7,rz=d,delay=1000+beta))
if __name__=='__main__':
    batch('slant',jobs(TILT,singles(POSES),OFF,25,1),workers=13)
