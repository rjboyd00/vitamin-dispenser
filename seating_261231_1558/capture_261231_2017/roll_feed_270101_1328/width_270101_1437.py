"""Fixed templates instead of one profile per mesh. Bucket according to the first floor span with >=0.16 mm nominal normal gap."""
from seat_270101_1428 import *
from dataclasses import replace
@dataclass(frozen=True)
class Width(Seat):
    bank_slope:float=.30
    family:tuple=(2.25,2.70,3.00)
    def apply(self,s):
        v=s.vs[0];x=v[:,0]-(v[:,0].min()+v[:,0].max())/2
        z=v[:,1]-v[:,1].min()
        need=(abs(x)-self.bank_slope*z).max()+self.gap*math.hypot(1.,self.bank_slope)
        toe=next((t for t in self.family if t>=need),None)
        if toe is None:raise ValueError((need,self.family))
        Seat.apply(replace(self,toe=toe),s)
        assert s.bank_specs[2]>=self.gap-1.e-7
by_model=steps[-1]
family=Width('three')
shared=Width('one',family=(3.,))
def work(job):
    p,off=(C,121000000)if job[3]==62.5 else (D4,146000000)
    out=try_all(job,[by_model,family,shared],p,off,engine=Measure)
    for rec in out:
        assert prior[str(rec['seed'])]['pose']==rec['pose']
    return out
if __name__=='__main__':
    jobs=plans(restricted(C),range(3))+plans(restricted(D4),range(3),31.25)
    np.random.default_rng(1437).shuffle(jobs)
    batch_run(jobs,'width_270101_1437.csv.gz',work,6)

