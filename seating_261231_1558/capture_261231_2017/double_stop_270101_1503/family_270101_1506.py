"""Fixed stock vs raised shelf, across all eligible narrow models with a centered flat margin."""
from raise_270101_1504 import *
def available():
    with gzip.open(folder.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt')as f:
        return [int(r['row'])for r in csv.DictReader(f)if r['7962_10']in ('ellipsoid','hull')]
@lru_cache(None)
def limit(i):
    v=lib.vertices(i).astype(float);x=v[:,0];x=x-.5*(x.min()+x.max())
    return min(np.min(np.sqrt(21.45**2-x*x)-(z-z.min()))for z in [v[:,1],-v[:,1]])
fams=available()
assert len(fams)==1022
group17=[i for i in fams if limit(i)>=17.70]
middle=depth('G173',17.30)
def heights(job):
    return compare(job,[legacy,middle,two],438000000)
if __name__=='__main__':
    print(len(group17),Counter(lib.cases[i]['shape']for i in group17),set(BOTH)&set(group17))
    trials=plans(group17,range(3))
    np.random.default_rng(9954).shuffle(trials)
    run_batch(trials,OUT_J/'family_270101_1506.csv.gz',heights,6)
