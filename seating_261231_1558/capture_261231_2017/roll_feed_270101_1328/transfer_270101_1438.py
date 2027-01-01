"""Fixed comparison on new geometries. Seven shape labels, weights set before the outcomes."""
from width_270101_1437 import *
from split_270101_1436 import Doors,platform_test
from collections import Counter
@dataclass(frozen=True)
class Fit(Width):
    def apply(self,s):
        v=s.vs[0];x=v[:,0]-(v[:,0].min()+v[:,0].max())/2
        z=v[:,1]-v[:,1].min()
        need=(abs(x)-self.bank_slope*z).max()+self.gap*math.hypot(1.,self.bank_slope)
        if need<=max(self.family):return super().apply(s)
        # Original rectangular walls for shapes outside the three bevel envelopes.
        s.bank_specs=(3.385,0,3.385-max(abs(x)))
sides=Fit('three')
flats=Doors('slow14',travel=4.35,release=12)
def selection():
    used=set(C)|set(D4)|set(assignment)|set(hold)|{int(lib.cases[i]['id'])for i in PANEL}
    sel=dict(oval=10,caplet=8,capsule=6,triangle=5,octagon=4,softgel=2,hexagon=1)
    with gzip.open(here.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt')as f:
        ids=[int(r['row'])for r in csv.DictReader(f)if r['7962_10'] in ('ellipsoid','hull')and int(r['row'])not in used]
    rng=np.random.default_rng(74258920)
    return {int(i):Narrow for shape,n in sel.items() for i in rng.choice([j for j in ids if lib.cases[j]['shape']==shape],n,replace=False)}
E=selection()
assert len(E)==36 and not set(E)&(set(C)|set(D4)) and all(active(i)for i in E)
def test_pair(job):
    off=173000000
    a=try_all(job,[original,parked],E,off)
    b,=try_all(job,[sides],E,off,engine=Measure)
    c,=platform_test(job,(flats,),E,off)
    rows=a+[b,c]
    for r in rows:
        for k in ('flat_width','bevel_height','centered_slack','fit_tenth','fit_quarter','closed_gap','undertravel'):
            r.setdefault(k,'')
        r.setdefault('checked',r['safe_check'] and r['park_ok'])
    assert len(set(t['pose']for t in rows))==1 and all(set(t)==set(a[0])for t in rows)
    return [{k:t[k]for k in a[0]} for t in rows]
if __name__=='__main__':
    print(sorted(E),flush=True)
    jobs=plans(E,range(3))
    np.random.default_rng(14389).shuffle(jobs)
    batch_run(jobs,'transfer_270101_1438.csv.gz',test_pair,6)

