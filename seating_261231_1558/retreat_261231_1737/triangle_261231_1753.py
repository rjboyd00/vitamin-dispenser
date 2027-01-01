"""All triangular cases split by mesh before varying the axial floor speed. Fresh paired starts."""
from profile_261231_1748 import *
from collections import Counter
timer=ct.CDLL(str(HERE/'timed_261231_1753.dylib')).timed
timer.argtypes=lateral.argtypes+[ct.c_double]
timer.restype=ct.c_int
def split():
    data={i:r['id']for i,r in enumerate(lib.cases) if r['shape']=='triangle'}
    rows=sorted(set(data.values()))
    random.Random(814002).shuffle(rows)
    dev=set(rows[:len(rows)//2])
    return [[i for i,k in data.items()if (k in dev)==side]for side in (True,False)]
def job(args):
    case,rep,seed,dt,arms=args
    delta=np.random.default_rng(seed+100000000).uniform(-.10,.10,6)
    fx=Profile(case,(0,1,'base'),delta,dt=dt)
    q=fx.pose(seed);s=np.array([fx.L,fx.W,fx.H,8,.10,.08,.03,.11])
    batch=[]
    for ms in arms:
        v=np.zeros(18)
        code=timer(fx.model._address,fx.data._address,fx.v.ctypes.data,len(fx.v),s.ctypes.data,q.ctypes.data,v.ctypes.data,None,1,ms/1000)
        assert code!=-4 and v[1]<=1e-5
        batch.append([case,fx.id,rep,seed,ms,dt,code,*[f'{x:.7g}'for x in v]])
    return batch
def tests(tag,cases,rounds,seed,steps,arms):
    jobs=[(c,r,seed+1000*c+r,dt,arms)for c in cases for r in range(rounds)for dt in steps]
    path=HERE/datetime.now().strftime(tag+'_%y%m%d_%H%M.csv.gz')
    tally=Counter()
    with gzip.open(path,'xt',newline='')as f,mp.get_context('spawn').Pool(8)as pool:
        w=csv.writer(f)
        w.writerow(['case','row','round','seed','ms','dt','code',*FIELDS])
        for batch in pool.imap_unordered(job,jobs,chunksize=3):
            w.writerows(batch)
            for r in batch:tally[r[5],r[4]]+=int(r[-1])
    print(path.name,len(cases),len(jobs)*len(arms),tally,flush=True)
if __name__=='__main__':tests('triangle',split()[0],6,2073000000,[.00025],[35,50,65,75,90,120,145])
