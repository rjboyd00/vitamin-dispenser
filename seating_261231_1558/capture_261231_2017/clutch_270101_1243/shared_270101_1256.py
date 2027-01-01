"""Matched motion for the same three insert geometries against per-model customization."""
from guard_270101_1251 import *
from collections import defaultdict
class Fixed(Center):
    target=None
    def track(self):
        true=self.cases[0]
        self.cases[0]=lib.cases[self.target]
        try:super().track()
        finally:self.cases[0]=true
        assert self.pocket==reference[self.target],(self.pocket,reference[self.target])
class Round(Fixed):target=2074
class Long(Fixed):target=9013
class Narrow(Fixed):target=7962
choices=(Round,Long,Narrow)
reference={c.target:fixture(c.target,'solo',0,62.5,Center).pocket for c in choices}
def panel():
    rows=list(csv.DictReader(gzip.open(D/'sharing_270101_1255.csv.gz','rt')))
    rng=np.random.default_rng(871265)
    used={lib.cases[i]['id']for i in PANEL}
    mapping={}
    for cls in choices:
        by=defaultdict(list)
        for row in rows:
            i=int(row['row'])
            if i in used or row[str(cls.target)+'_10'] not in ('ellipsoid','hull'):continue
            assert lib.cases[i]['id']==i and active(i)
            by[row['shape']].append(i)
        # One of each available shape family, then uniform draws from the remaining models.
        members=[int(rng.choice(by[k]))for k in sorted(by)]
        pool=sorted(set(sum(by.values(),[]))-set(members))
        members+=list(map(int,rng.choice(pool,12-len(members),replace=False)))
        used.update(members)
        for i in members:mapping[i]=cls
    assert len(mapping)==36
    return mapping
assignment=panel()
def run_shared(job):
    i=job[0]
    cls=assignment[i]
    out=[]
    for obj in (Center,cls):
        row,=test(job,[debounce],90000000,obj)
        row.update(insert=cls.target,fixed=obj==cls)
        assert row['nominal_flat'] or obj==Center
        out.append(row)
    assert out[0]['pose']==out[1]['pose']
    return out
if __name__=='__main__':
    print({k.__name__: [i for i,c in assignment.items()if k==c]for k in choices})
    batch([(i,l,r,62.5,1)for r in range(4)for i in assignment for l in loads[:3]],
       'shared_270101_1256.csv.gz',run_shared,6)
