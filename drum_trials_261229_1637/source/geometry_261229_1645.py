from testbench_261229_1644 import *
def guide(name,tip=-3,ceiling=32.8,floor=26,pad=-15,front=-6.5,wide=5.8,flare=1.85,upper=18.,chute=-18.):
    return dict(BASE,name=name,r=4.96,seat=13.28,flare=flare,flare_z=19.1,
                left=[[-wide,0],[-wide,22], [chute,floor],[-21.5,52]],
                right=[[5.7,0],[5.7,ceiling],[tip,ceiling],[tip,ceiling+2.3],[upper,52]],
                paddle=None if not pad else [[pad-2,41],[pad+.5,41],[pad+.5,44],[pad-2,46]],paddle_y=front)
def staged(c,suffix=''):
    return dict(c,initial=-65,dwell=.08,name=c['name']+suffix)
def active(c,shake=1.6,suffix='_shake',side=.65,axis=0,freq=22):
    return dict(staged(c),shake=shake,side=side,axis=axis,freq=freq,name=c['name']+suffix)
if __name__=='__main__':
    vr=variants()
    batch([vr['original'],vr['open_drum'],vr['roof'],guide('low',-3,34,29,-14,-1,6.4),
      guide('high',-1,38,31,-15,-1,6.4),
      guide('under',-3,37,33,None,wide=6.4),guide('ramp',1,38,34,-15,0,7.2,upper=20),
      guide('elbow',-5,39,29,-15,-3,6.5,upper=15),
      guide('bay',-5,39,28,None,wide=9,upper=17),
      guide('jaw',-2,37,30,-15,0,7,upper=10),
      active(vr['roof']),active(guide('high',-1,38,31,-15,-1,6.4)),active(guide('bay',-5,39,28,None,wide=9,upper=17)),
      active(vr['roof'],2.0,'_lateral',1.1,1,17)], list(range(1,13)),2,'geometry',5)
