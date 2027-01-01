from focus_261231_0108 import *
def tune(name,cap=None,**changes):
    arm=variant('t_'+name,CAND,ENTRY,**changes)
    if cap:CAPS[arm]=cap
    return arm
COMMON=[REF,'r_sync14',CAND, 'r_b115_h11_f18_p1',tune('oval',delay=0),
        rail('short',rise=6), 'r_b115_h6_f18_p-1', 'r_b90_h6_f18_p1']
CROSS=[tune(f'{n}_{int(h*10)}',teeth=n,relief=h) for n in (3,4,5,6,7,8) for h in (1.2,2.0,2.7,3.4,4.2) if (n,h)!=(5,2.7)]
CROSS+=[tune(style,Cap(style)) for style in ('early','tent','late','round','flat','chamfer','reverse')]
CROSS+=[tune('smooth',teeth=1,relief=0)]
CROSS+=[tune(f'{rise}_{b}deg',rise=rise,delay=b+1000) for rise in (5,6,7,8) for b in (100,110,120,130,140)]
CROSS+=[tune(f'lag{i}',stagger=i/100) for i in (15,25,35,50)]
CROSS+=[tune(f'gap{x}',gap=-x/10) for x in (12,20,36,44,50)]
EXTRA=[(0,0,-58),(18,1,-60),(35,-1.7,-57),(55,2,-57),(68,1,-60),(87,-1.3,-60)]
def additional():
    return singles(EXTRA)
if __name__=='__main__':
    batch('tune',jobs(COMMON+CROSS,singles(POSES),OFF,25,1),workers=11)
    batch('isolated',jobs(COMMON,additional(),OFF,12.5,1)+jobs([REF,CAND],additional(),OFF,5,1),workers=12)
