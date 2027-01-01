"""Shape only the installed mouth, jaw entry, or timing. Hold interlock limits fixed."""
from audit_270101_1532 import *
from fixture_261231_1615 import vec
@dataclass(frozen=True)
class Guide(Jaw):
    ledge:float=.65
    parked:int=0
    closure:float=.075
    offset:float=0.
    bevel:float=0.
    tongue:float=0.
    entry:float=0.
    def apply(self,s):
        super().apply(s)
        if self.offset or self.bevel or self.tongue:
            for i,side in [(78,-1),(79,1)]:
                el=ET.fromstring(s.assets[i])
                v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
                assert len(v)==10 and np.allclose(abs(v[:4,0]),5.05)
                # Offset both inner edges together. Retain the original gap, height and outer faces.
                v[:6,0]+=self.offset
                v[4:6,0]+=side*self.bevel
                v[:4,1]+=self.tongue*(v[:4,1]<0)
                assert np.min(abs(v[:4,0]))>3.4 and np.min(abs(v[4:6,0]))>np.min(abs(v[:4,0]))
                el.set('vertex',vec(v));s.assets[i]=ET.tostring(el,encoding='unicode')
        if self.entry:
            for i,side in [(3,-1),(4,1)]:
                el=ET.fromstring(s.assets[i])
                v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
                subset=(abs(v[:,0])<5)&(v[:,1]>-15)
                assert np.count_nonzero(subset)==1
                v[subset,0]+=self.entry
                el.set('vertex',vec(v));s.assets[i]=ET.tostring(el,encoding='unicode')
baseline=Guide('sweepV75')
geometry=[baseline,Guide('sideL',offset=-.85),Guide('sideR',offset=.85),Guide('farL',offset=-1.35),
          Guide('farR',offset=1.35),Guide('long',bevel=1.65),Guide('steep',bevel=-1.15),
          Guide('end',tongue=2.6),Guide('flat',throat=3.),Guide('track',throat=.65),
          Guide('left',entry=-1.1),Guide('right',entry=1.1),Guide('broad',rim=2.85,lip=1.),
          Guide('shallow',bank=.50),Guide('roof',cover=4.6),Guide('roofPark',cover=4.6,parked=4)]
timings=[Guide('late30',lag=.03),Guide('late70',lag=.07),Guide('late110',lag=.11),
         Guide('close120',closure=.12),Guide('close45',closure=.045),Guide('slow',closure=.16),
         Guide('park',parked=4),Guide('park30',parked=4,lag=.03),Guide('park70',parked=4,lag=.07),
         Guide('parkSlow',parked=4,closure=.15),Guide('parkNarrow',parked=4,opening=1.1),
         Guide('extra',delay=12),Guide('partial',backoff=1.6),Guide('tiny',backoff=2.25)]
def screen_ids():
    # Take some of each shape, including all triangles. Reserve other models for confirmation.
    rng=np.random.default_rng(34015)
    out=set()
    for shape,n in [('caplet',9),('oval',9),('octagon',2),('triangle',3),('hexagon',1)]:
        items=[i for i in group17 if lib.cases[i]['shape']==shape]
        out.update(map(int,rng.choice(sorted(items),n,replace=False)))
    return sorted(out)
learn_ids=screen_ids()
held_ids=sorted(set(group17)-set(learn_ids))
def run_study(jobs,stem,fn,workers=6):
    np.random.default_rng(34338).shuffle(jobs)
    run_batch(jobs,K/(stem+'.csv.gz'),fn,workers)
if __name__=='__main__':
    mode=sys.argv[1]
    sets={'shape':geometry,'time':timings}
    run_study(plans(learn_ids,[0]),mode+'_270101_1534',lambda job:compare(job,sets[mode],438000000,impl=Motion),6)
