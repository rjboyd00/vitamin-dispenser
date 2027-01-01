"""A second, targeted search allowing pockets outside the aspect-ratio grid."""
from targets_261229_2337 import FIVE,CHOICES,SINGLE
from testset_261229_2334 import *
import itertools
# Sampling centers of permissible intervals to 0.05 mm, nominal gap span + 0.60 mm
SPECIAL={'Aflat':(11.65,10.05,4.45,12.25),'Acommon':(9.75,9.65,4.,10.35),
         'Upair':(5.15,5.70,11.45,5.75)}
PAIRS={'Aflat':('far10','adderall'),'Acommon':('far5','adderall'),'Upair':('zoloft','d3')}
def intervals():
    # Both members of a potential pair must be able to seat in one and the same pocket.
    possible=set()
    for p,q in itertools.combinations(SINGLE,2):
        for a,b in itertools.product('AU',repeat=2):
            lo=[0]*3;hi=[26.6,13,13.7]
            for item,posture in [(p,a),(q,b)]:
                l,x,h=DATA[item][2:5]
                y,z=(l,h) if posture=='A' else (h,l)
                lo=np.maximum(lo,[y+.4,x+.4,z+max(.15,22-math.sqrt(22.30**2-(x/2)**2))])
                hi=np.minimum(hi,[y+min(3,y*.6),x+min(2.75,x*.55),z+min(1.75,z*.33)])
            if all(lo<=hi):
                possible.add((a,b,frozenset([p,q])))
                print('possible',a,b,p,q,lo.round(4),hi.round(4),flush=True)
    return possible
def test():
    from palette_261229_2333 import check
    possible=intervals()
    assert possible=={(k[0],k[0],frozenset(pair)) for k,pair in PAIRS.items()}
    # No triangle of mutually compatible items and at most two disjoint edges.
    assert len(set.union(*(set(x) for x in PAIRS.values())))==5
    for k,pair in PAIRS.items():
        DRUMS[k]=SPECIAL[k]
        assert check(np.array([DATA[p][2:5] for p in pair]),k)[0].all()
    for p,k in SINGLE.items():
        assert check(np.array([DATA[p][2:5]]),k)[0][0]
    return True
if __name__=='__main__':
    test()
    jobs=[]
    for k,pair in PAIRS.items():
        for p in pair:
            jobs.append(([config(CASES[p],k,SPECIAL[k],a,'direct') for a in [0,15]],range(3541,3549),2))
    run('named',jobs,10)
