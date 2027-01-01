"""Vary width and height separately. Leave the guide taper and cradle unchanged."""
from motion_261230_0027 import *
from layout_261230_0026 import SIZES
from itertools import product
def track(p,extra,height,mode='fixed',fill=16):
    c=design(p,'track','cradle',mode,fill)
    w=(SIZES[c['drum']][-1]+extra)/2
    c.update(left=[[-w,0],[-w,height],[-16,52]],right=[[w,0],[w,height],[16,52]],
             name=f'track{round(extra*100)}h{height}.cradle.{mode}',extra=extra,channel_top=height)
    return c
def best():
    groups=group(get('spacing'),lambda r:r['design'].split('.')[0])
    def key(k):
        n,ok,s,t,e,m,p=score(groups[k])
        return -ok,m,p,s+t,k
    rank=sorted(groups,key=key)
    assert len(rank)==9
    for k in rank:
        print(k,score(groups[k]),flush=True)
    x,z=next(k for k in rank if k!='track125h37').removeprefix('track').split('h')
    return int(x)/100,int(z)
if __name__=='__main__':
    cases=[track(p,d,t) for p,d,t in product(['jp36','BB1','BI1','oil'],[.75,1.25,2.25],[28,37,43])]
    experiment('spacing',cases,range(6301,6306),1,Guided,5)
