from testbench_261229_1644 import *
if __name__=='__main__':
    short=dict(BASE,name='short',length=11.,diameter=7.8,mass=.46,fill=69)
    roundpill=dict(BASE,name='coin',shape='round',diameter=11.2,length=6.5,mass=.75,fill=47)
    oval=dict(BASE,name='oval',shape='ellipsoid',diameter=10,length=18,thickness=7,mass=.7,fill=50)
    shortcup=dict(short,name='shortcup',span=12.5,seat=13.95,r=4.35,flare_z=19.7)
    batch([short,shortcup,roundpill,oval], list(range(1,9)),1,'variety',6)
