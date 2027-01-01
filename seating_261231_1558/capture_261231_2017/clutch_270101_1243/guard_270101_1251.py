"""Test the real projecting shaft end, a closure around it, and a continuous center web."""
from broad_270101_1249 import *
from spacer_270101_1212 import box
class Stub:
    cover=False
    web=False
    def track(self):
        super().track()
        if self.cover:
            self.static.extend([box((0,-22.675,-3.5),(16,1,1.5)),box((0,-21.4375,-6),(16,2.2375,1))])
        if self.web:
            self.static.append(self.hull([[x,y,z] for x in (-1.,1.) for y,h in [(-77.95,18.88),(-28.95,25.35)] for z in [1.,h]]))
        k,=[k for k,g in enumerate(self.mechanism)if 'name="drum"'in g]
        stub='<geom name="stub" type="cylinder" pos="0 -19.95 0" size="4 .75" euler="1.5707963268 0 0"/>'
        self.mechanism[k]=self.mechanism[k].replace('</body>',stub+'</body>')
class Shaft(Stub,Combined):pass
class Guarded(Shaft):cover=True
class Center(Guarded):web=True
class Raised(Stub,Crown):cover=web=True

class Inspect(Log):
    def inspect(self,c):
        r=super().inspect(c)
        x,st,ev,status=self.arrays
        n=self.s.n
        q=x[:,-7*n:].reshape(len(x),n,7)
        below=(q[:,:,1]<-19.2)&(q[:,:,2]<13)&(q[:,:,2]>-32)
        floor=(q[:,:,1]<-19.2)&(q[:,:,2]<8)&(q[:,:,2]>-32)
        rows,ids=np.nonzero(below)
        risk=bool(len(rows))
        if risk:
            j=rows[0]
            point=','.join('%.3f'%u for u in q[j,ids[0],:3])
        else:point=''
        return dict(**r,below_stairs=risk,low_bed=bool(floor.any()),under_end=bool(below[-1].any()),
                    below_first=rows[0]*.01 if risk else '',below_point=point,
                    intact_check=r['strict_broad']and not risk)
core.Trial=Inspect
def run_web(job):
    out=[]
    for cls in (Guarded,Center,Raised):
        out+=test(job,[debounce],80000000,cls)
    return out
def challenge_leaks(job):
    out=[]
    for cls in (Combined,Shaft,Guarded,Center):
        out+=test(job,[three],70000000,cls)
    return out
def challenge_time(job):
    out=[]
    for cls in (Guarded,Center):
        out+=test(job,[debounce],80000000,cls)
    return out
if __name__=='__main__':
    if sys.argv[-1]=='guard':
        batch([(i,l,r,62.5,1)for r in range(4)for i in group for l in loads],
             'guarded_270101_1251.csv.gz',run_web,5)
    elif sys.argv[-1]=='leak':
        batch([(i,l,r,us,1)for i in (12717,12741,12757,6020) for l in ('last2','pile')
             for us in (62.5,125)for r in range(4)],'leak_270101_1251.csv.gz',challenge_leaks,4)
    elif sys.argv[-1]=='sensitivity':
        batch([(i,l,r,us,stress)for i in (2074,9013,7962,12717)for l in loads for r in range(4)
              for us,stress in ((125,1),(62.5,2))],'sensitivity_270101_1251.csv.gz',challenge_time,4)
