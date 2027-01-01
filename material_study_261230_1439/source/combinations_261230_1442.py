"""Leave out one zone at a time and test different material responses on the slide and drum."""
from screen_261230_1441 import *
@dataclass(frozen=True)
class Mix(Setting):
    second:str=''
    e2:float=.55
    mu2:float=.60
    k2:float=4000
    rr2:float=.016
    def laws(self):
        data=super().laws().splitlines(True)
        for z in self.second:
            assert z in self.zones
            data[int(z)-1]=text([self.k2,damping(self.e2),self.mu2,self.rr2])
        return ''.join(data)
def dual(z,main,z2,other,u=25,cycles=2):
    e,m,k,r=main
    return Mix(zones=z,pad_e=e,pad_mu=m,pad_k=k,pad_rr=r,second=z2,e2=other[0],mu2=other[1],k2=other[2],rr2=other[3],us=u,cycles=cycles)
EVERY='12345678'
FACE=(.40,.25,4000,.008)
FOAM=(.40,.60,4000,.016)
MILD=(.55,.30,4000,.008)
def combos():
    out={}
    for i in EVERY:
        out['except_'+i]=setting(EVERY.replace(i,''),CASES['damped'])
    for z in ('678','345678','2345678','12345','1238','3458','38','238','34','458','45678'):
        out['group_'+z]=setting(z,CASES['damped'])
    for mu in (.18,.23,.35,.40,.45,.50,.70):
        out[f'mu_{mu:.2f}']=setting(EVERY,(.4,mu,8000,.008))
    for name,law in [('smooth',FACE),('light',MILD),('foam',FOAM),('lowdrag',(.65,.18,8000,.008)),
                     ('springy',(.75,.60,4000,.016)),('harder',(.55,.3,8000,.008)),('rr_only',(.4,.3,8000,.016)),
                     ('soft_only',(.4,.3,4000,.008))]:
        out[name]=setting(EVERY,law)
    for z in ('3','4','46','8','678','123','345','12345'):
        out['bare_'+z]=dual(EVERY,FACE,z,FOAM)
    return out
def split_tasks(hybrid):
    return [(BASE,p,name,s) for name,s in combos().items() if isinstance(s,Mix)==hybrid for p in SCREEN]
if __name__=='__main__':
    # The mixed contacts have a second set of parameters. Keep separate CSV schemas.
    batch('combos',split_tasks(False),workers=11)
    batch('hybrid',split_tasks(True),workers=11)
