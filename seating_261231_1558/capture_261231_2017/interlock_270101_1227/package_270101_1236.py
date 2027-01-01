"""Locked exploratory package. Compare on new starts with the same raised-ray controller."""
from challenge_270101_1234 import *
from fingers_270101_1231 import Back

class Fence:
    def track(self):
        super().track()
        h=float(self.cases[0]['width_mm'])/2+.525
        b,_,f=self.pocket
        if h>3.68 or f<=14.4:return
        k,=[j for j,o in enumerate(self.mechanism) if 'name="drum"' in o]
        lips=[self.hull([[sg*x,y,z]for x in (h,4.58)for y in (-12.20,self.face)for z in (f,21.28)])for sg in (-1,1)]
        self.mechanism[k]=self.mechanism[k].replace('</body>',''.join(lips)+'</body>')
        self.pocket=(b,h,f)

class Combined(Fence,Back):pass
class RearOnly(Fence,Setback):pass

def paired(job):
    i,l,r,us,stress=job
    rows=assess(job,Combined)
    if lib.cases[i]['width_mm']<=6.31 and us==62.5 and stress==1:rows+=assess(job,RearOnly)
    return rows
def assess(job,candidate):
    i,l,r,us,stress=job
    if l=='mixed':
        # Obstruction challenge. The throat and pocket are sized for the first geometry.
        group=np.random.default_rng(7753042+i*29+r).permutation([2074,12505,3661,12519])
        s=candidate.__new__(candidate)
        s.variant='shelf'
        Scene.__init__(s,baseline,[lib.cases[k] for k in [i,*group]],lib,us*1e-6)
    else:s=candidate(i,l,'shelf',us)
    tr=Trial(s,i,l,r,us,stress)
    out=[]
    for c in [three]:
        row=tr.inspect(c)
        x,st,ev,log=tr.arrays
        # Engineering flag for possible clipping of the assumed 0.30 mm beam in a 0.60 mm bore.
        optical_margin=.15-math.hypot(tr.dx,tr.dz)
        rotor_margin=min(math.hypot(x0+tr.dx,z0+tr.dz)-22-.2946-.15 for x0,z0 in (
           [(0,22.65),(-3.5,22.35),(3.5,22.35)] if c.sides else [(0,22.65)]))
        warnings=min(rotor_margin,optical_margin)<=0
        turn=row['turn']
        high=complete=intrusion=''
        if turn>=0 and turn<len(x):
            spans=[];roster=[]
            for idx,p in enumerate(x[turn,-s.n*7:].reshape(-1,7)):
                v=s.vs[idx]@rotation(p[3:]).T+p[:3]
                lo,hi=v.min(0),v.max(0)
                if lo[2]>=22 or hi[2]<12.95 or hi[1]<-12.375 or lo[1]>s.face or lo[0]>4.80 or hi[0]<-4.80:continue
                spans.append(hi[2])
                if lo[1]>=-12.425 and hi[1]<=s.face+.05 and lo[2]>=s.pocket[2]-.05 and np.max(v[:,0]**2+v[:,2]**2)<22.05**2:
                    roster.append(idx)
            high=bool(spans and max(spans)>22.05)
            complete=len(roster);intrusion=len(spans)
        out.append(dict(**row,min_bore=optical_margin,min_rotor=rotor_margin,clip_possible=warnings,high=high,
                      whole=complete,near=intrusion,strict_no_clip=row['success'] and not warnings))
    for obj in out:obj.update(hardware=candidate.__name__,width=round(2*s.pocket[1],3))
    return out

if __name__=='__main__':
    group=[i for i in PANEL if active(i)]
    main=[(i,l,r,62.5,1)for l in ('pile','mixed','last2','solo')for i in group for r in range(4)]
    extra=[(i,l,r,62.5,1)for l in ('pile','mixed','last2','solo')for i in (9013,2074)for r in range(4,12)]
    compare=[(i,l,r,125,1)for l in ('pile','mixed','last2','solo')for i in (9013,2074)for r in range(12)]
    fault=[(i,l,r,62.5,2)for l in ('pile','mixed','last2','solo')for i in (9013,2074)for r in range(12)]
    assert len(group)==23 and len(main)==368
    batch(main+extra+compare+fault,'package_270101_1236.csv.gz',paired,6)

