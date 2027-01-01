from trials_261229_1640 import *

def roof(name,tip=-3,ceiling=32.8,floor=26,pad=-15,front=-6.5,wide=5.8,flare=1.85,dx=0):
    return dict(BASE,name=name,r=4.96,seat=13.28,flare=flare,flare_z=19.1,
                left=[[-wide,0],[-wide,22],[-18,floor],[-21.5,52]],
                right=[[5.7,0],[5.7,ceiling],[tip,ceiling],[tip,ceiling+2.3],[18+dx,52]],
                paddle=None if not pad else [[pad-2,41],[pad+.5,41],[pad+.5,44],[pad-2,46]],paddle_y=front)

if __name__=="__main__":
    trials=[roof('long',-7,33,27,None),roof('short',0,33,28,None),
            roof('brush',-3,33,26),roof('tight',-4,32,29,-16,-10),
            roof('steep',-3,34,31,-16,-7),roof('drop',-.5,34,29,-13,-10),
            roof('low',-2,32,29,-15,-8,wide=7.6),
            roof('steer',-3,34,29,-14,-1,wide=6.4),
            roof('angled',-1,33,26,-16,-10,wide=8,flare=3.5,dx=-9)]
    batch(trials,list(range(1,13)),3,'guided',8)
