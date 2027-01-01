from teeth_261231_0103 import *
from profile_261231_0103 import CAPS,Cap
def shaped(name,spec,**kw):
    arm=rail(name,**kw);CAPS[arm]=spec
    return arm
CONTOUR=[REF]
for kind in ('early','tent','late','round','flat','chamfer'):
    for n in (3,5,7):
        CONTOUR.append(shaped(f'{kind}_{n}',Cap(kind),teeth=n))
for w in (7.5,12.5,14.5):
    for style in ('saw','reverse','tent'):
        CONTOUR.append(shaped(f'w{round(w*10)}_{style}',Cap(style,outer=w)))
for dz in (-3,-1,1.5,3):
    CONTOUR.append(shaped(f'ledge_{dz}',Cap(ledge=dz)))
if __name__=='__main__':batch('contour',jobs(CONTOUR,LARGE[:12],OFF,25,3),workers=13)
