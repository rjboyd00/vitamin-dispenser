"""Factorial transfer experiment. Set each dimension to the custom or family value independently."""
from shared_270101_1256 import *
from itertools import product
from functools import lru_cache
dims=('length_mm','width_mm','thickness_mm')
def spans(i,config):
    actual=lib.cases[i];template=lib.cases[assignment[i].target]
    return tuple((template if q=='1'else actual)[k]for k,q in zip(dims,config))
def pocket(i,config):
    l,w,h=spans(i,config)
    f=math.sqrt(21.8**2-4.58**2)-h-.55
    assert f>14.4
    return (-12.375+l+1.2+12.375, w/2+.525 if w/2+.525<=3.68 else 4.8,f)
@lru_cache(maxsize=16)
def make(config):
    class Mix(Center):
        def track(self):
            original=self.cases[0]
            i=original['case_id']
            self.cases[0]=dict(original,**dict(zip(dims,spans(i,config))))
            try:super().track()
            finally:self.cases[0]=original
            assert np.allclose(self.pocket,pocket(i,config),atol=1e-8,rtol=0)
    return Mix
def key(row):return int(row['case']),row['load'],int(row['rep'])
archive=defaultdict(list)
with gzip.open(D/'shared_270101_1256.csv.gz','rt')as f:
    for row in csv.DictReader(f):archive[key(row)].append(row)
def compute(job):
    i,l,r,us,stress=job
    by_shape={}
    for row in archive[i,l,r]:
        config='111' if row['fixed']=='True'else '000'
        obj=dict(row)
        del obj['fixed']
        by_shape[pocket(i,config)]=(config,obj)
    assert len(by_shape)==2
    runs=[]
    for q in product('01',repeat=3):
        config=''.join(q)
        shape=pocket(i,config)
        fresh=shape not in by_shape
        if fresh:
            obj,=test(job,[debounce],90000000,make(config))
            obj['insert']=assignment[i].target
            by_shape[shape]=(config,obj)
        origin,obj=by_shape[shape]
        assert str(obj['nominal_flat'])=='True'
        assert float(obj['pocket_width'])==round(2*shape[1],3)
        assert abs(float(obj['floor'])-shape[2])<.00001
        assert obj['pose']==archive[i,l,r][0]['pose']
        runs.append(dict(**obj,setting='p'+config,axis_mm=round(shape[0],4),computed=fresh,source='p'+origin))
    assert all(set(v)==set(runs[0])for v in runs)
    return runs
if __name__=='__main__':
    print(len(archive),'paired starts')
    batch([(*k,62.5,1)for k in archive],'factor_270101_1258.csv.gz',compute,7)
