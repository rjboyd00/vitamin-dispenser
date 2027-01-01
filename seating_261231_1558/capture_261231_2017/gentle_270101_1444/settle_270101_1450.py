"""Paired 2 x 2 start timing and modest compliance. No change to the time allowed to reach detection."""
from coupling_270101_1447 import *
def build_start():
    p=folder/'delayed_270101_1450.cpp'
    code=(folder/'observer_270101_1444.cpp').read_text()
    for a,b in [('double theta=0,omega=nominal,slow=0;', 'double theta=0,omega=0,slow=0;'),
        ('const double command=w;','const double command=w*step01((t-.160)/.100);')]:
        assert code.count(a)==1
        code=code.replace(a,b)
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert p.read_text()==code
    func=engine(p)
    func.argtypes=observe.argtypes
    return func
late=build_start()
class Rest(Monitor):
    def solver(self,*args):
        return late(*args,self.zone.ctypes.data,self.data.ctypes.data)
def roster():
    # Prioritize models unused by the paired tuning panels. Reuse only where necessary.
    rows=list(csv.DictReader(gzip.open(folder.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt')))
    specs={Narrow:dict(softgel=3,triangle=3,caplet=3,capsule=3,oval=3,octagon=1),
           Round:dict(round=3,diamond=2,square=2,triangle=1,hexagon=1,pentagon=1),
           Long:dict(capsule=1,caplet=3,oval=2,triangle=2,octagon=2)}
    out={};rng=np.random.default_rng(50429)
    for cls,counts in specs.items():
        for shape,n in counts.items():
            pool=[int(r['row'])for r in rows if r[str(cls.target)+'_10']in ('ellipsoid','hull')and r['shape']==shape and int(r['row'])not in out]
            rng.shuffle(pool)
            pool.sort(key=lambda i:(i in samples,i in catalog))
            assert len(pool)>=n,(shape,len(pool),n)
            for i in pool[:n]:out[i]=cls
    assert len(out)==36 and all(active(i)for i in out)
    return out
valid=roster()
soft=pad('mild',up+' floor',.23,.00125,.395)
def compare_start(job,controls=(False,True)):
    i=job[0];cls=valid[i]
    profile=corrected(i)[0] if cls==Narrow else original
    out=[]
    for delay in controls:
        for face in [ref,soft]:
            engine=partial(Rest if delay else Monitor,face=face)
            r,=try_all(job,[profile],{i:cls},307000000,guarded,engine)
            r['face']+=('_wait' if delay else '')
            r['new_model']=i not in catalog
            r['new_pilot']=i not in samples
            out.append(r)
    assert len({t['pose']for t in out})==1
    return out
if __name__=='__main__':
    print('overlaps',set(valid)&set(samples),set(valid)&set(catalog))
    refined='fine'in sys.argv
    trials=plans(valid,[0],31.25)if refined else plans(valid,range(3))
    np.random.default_rng(87754).shuffle(trials)
    run_batch(trials,folder/('fine_270101_1450.csv.gz' if refined else 'wait_270101_1450.csv.gz'),compare_start,4 if refined else 6)
