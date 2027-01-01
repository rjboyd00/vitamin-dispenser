"""Pilot using identical starting pose and perturbations. Factor effects are hypothetical."""
from surface_270101_1444 import *
catalog=assignment|hold|C|D4|E
def panel24():
    order=Counter({'softgel':3,'round':3,'triangle':3,'caplet':3,'oval':3,'capsule':2,'octagon':2,'square':2,'diamond':1,'hexagon':1,'pentagon':1})
    rng=np.random.default_rng(70421446)
    out={}
    for k,n in order.items():
        pool=sorted(i for i in catalog if lib.cases[i]['shape']==k)
        for i in rng.choice(pool,n,replace=False):out[int(i)]=catalog[i]
    assert len(out)==24 and len(set(out.values()))==3
    return out
samples=panel24()
up='stair hopper'
insert='floor'
landing='lip back jaw floor wall'
damped=pad('upstream',up)
gentle=pad('targeted',up+' '+insert)
screen=[ref,pad('floor',insert),pad('entry',landing),pad('steps','stair'),damped,gentle,
        pad('grippy',up+' '+insert,.60),pad('mild',up+' '+insert,.23,.00125,.395)]
def run(job):
    c=samples[job[0]]
    out=trials(job,c,247000000,screen)
    for hz in [15.]:
        u=trials(job,c,247000000,[ref,gentle],control=replace(guarded,hz=hz))
        for t in u:t['face']+='15'
        out.extend(u)
    assert len({z['pose']for z in out})==1
    return out
if __name__=='__main__':
    print(samples)
    jobs=plans(samples,range(3))
    np.random.default_rng(22446).shuffle(jobs)
    run_batch(jobs,folder/'pilot_270101_1446.csv.gz',run,6)
