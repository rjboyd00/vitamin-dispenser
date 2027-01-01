"""Separate transfer check. No earlier 23- or 36-model panel members. Finer integration."""
from shared_270101_1256 import *

def sample():
    rows=list(csv.DictReader(gzip.open(D/'sharing_270101_1255.csv.gz','rt')))
    rng=np.random.default_rng(2701011300)
    used={lib.cases[i]['id']for i in PANEL}|set(assignment)
    out={}
    for cls in choices:
        pool=[int(r['row'])for r in rows if int(r['row'])not in used and r[str(cls.target)+'_10']in ('ellipsoid','hull')]
        for i in rng.choice(pool,12,replace=False):
            i=int(i)
            assert lib.cases[i]['id']==i and active(i)
            out[i]=cls
            used.add(i)
    assert len(out)==36 and not set(out)&set(assignment)
    return out
hold=sample()
class Axial(Center):
    def track(self):
        orig=self.cases[0]
        family=hold[orig['case_id']].target
        self.cases[0]=dict(lib.cases[family],length_mm=orig['length_mm'])
        try:super().track()
        finally:self.cases[0]=orig
        assert self.pocket[1:]==reference[family][1:]
        assert abs(self.pocket[0]-orig['length_mm']-1.2)<1e-8

def test_hold(job):
    cls=hold[job[0]]
    out=[]
    for mode,design in [('custom',Center),('shared',cls),('shorten',Axial)]:
        r,=test(job,[debounce],100000000,design)
        r.update(insert=cls.target,option=mode)
        out.append(r)
    assert len(set(r['pose']for r in out))==1
    return out

if __name__=='__main__':
    print({k.__name__:[i for i,c in hold.items()if k==c]for k in choices})
    batch([(i,l,r,31.25,1)for r in range(4)for i in hold for l in loads[:3]],
          'holdout_270101_1300.csv.gz',test_hold,7)
