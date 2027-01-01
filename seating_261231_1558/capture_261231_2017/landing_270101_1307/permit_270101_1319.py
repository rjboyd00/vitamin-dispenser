"""Independent short-latency veto path on the same noisy sensors. Protected drive tests."""
from pace_270101_1318 import *
class Local(Cutout):
    solver=staticmethod(engine(here/'permit_270101_1319.cpp'))
    latency=1.
    def settings(self,c):return super().settings(c)+[self.latency]
    def trial(self):
        r=super().trial()
        return dict(**r,fast_denials=int(self.arrays[-1][80]),latency_ms=self.latency)
class Slow(Local):latency=5.
guarded=replace(testdrive,name='local')
plain=replace(zero,name='reference',reference=False)
def pair(job,models,offset,include_ref=False,cls=Local):
    rows=[]
    if include_ref:rows.append(make_trial(job,plain,models,offset,Cutout).trial())
    z=make_trial(job,guarded,models,offset,cls).trial()
    if include_ref:
        assert rows[0]['pose']==z['pose']
        rows[0].update(fast_denials=0,latency_ms='')
    return rows+[z]
def untouched():
    rows=list(csv.DictReader(gzip.open(here.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt')))
    used=set(assignment)|set(hold)|set(new_panel())|{lib.cases[i]['id']for i in PANEL}
    rng=np.random.default_rng(2701011319)
    out={}
    for cls in choices:
        pool=[int(r['row'])for r in rows if int(r['row'])not in used and r[str(cls.target)+'_10']in ('ellipsoid','hull')]
        for i in rng.choice(pool,12,replace=False):
            i=int(i);assert active(i) and lib.cases[i]['id']==i
            used.add(i);out[i]=cls
    assert len(out)==36
    return out
if __name__=='__main__':
    mode=sys.argv[-1]
    if mode=='fresh':
        models=untouched()
        run_batch(plans(models,range(3),31.25),'fresh_270101_1319.csv.gz',partial(pair,models=models,offset=146000000,include_ref=True),5)
    elif mode=='stress':
        panel=new_panel()
        run_batch(plans(panel,[0],62.5,2),'stress_270101_1319.csv.gz',partial(pair,models=panel,offset=121000000,include_ref=True,cls=Slow),4)
    else:
        panel=new_panel()
        run_batch(plans(panel,range(3)),'local_270101_1319.csv.gz',partial(pair,models=panel,offset=121000000),5)

