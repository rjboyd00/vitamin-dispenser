"""Use the 0.65 mm ramps in the full 89-model thin set and on new launches for both problem models."""
from walls_270101_1507 import *
twin=next(p for p in wall_options if p.name=='twin')
low=replace(twin,name='twin173',crown=17.30-BASE)
broad_key=438000000
def vfit(i,p):
    v=lib.vertices(i).astype(float)
    x=v[:,0]-.5*(v[:,0].min()+v[:,0].max())
    support=np.maximum(0.,(np.abs(x)-p.inner)*p.ledge/(p.bot-p.inner))
    def margin(z):
        z=z-z.min()
        lift=max(support-z)
        radius=max(np.hypot(x,BASE+p.crown+lift+z))
        return 22.-radius,lift
    values=[margin(z)for z in (v[:,1],-v[:,1])]
    return dict(min_flat_margin=min(j[0]for j in values),lift=max(j[1]for j in values),wall_slack=p.bot-max(abs(x)))
def evaluate(job,profiles,off,face=ref):
    a=compare(job,profiles,off,face=face)
    for r,p in zip(a,profiles):
        r.update(vfit(job[0],p)if isinstance(p,Shape17)else dict(min_flat_margin='',lift='',wall_slack=''))
    return a
def broad(job):return evaluate(job,[twin,low],broad_key)
def unseen(job):return evaluate(job,[legacy,two,twin,low],476000000)
def archive7(row):
    job=(*key(row),float(row['us']),1)
    face=next(x for x in screen if x.name==row['face'])
    return evaluate(job,[twin,low],173000000 if job[0]==8178 else 247000000,face=face)
if __name__=='__main__':
    if 'broad'in sys.argv:
        jobs=plans(group17,range(3))
        np.random.default_rng(55221).shuffle(jobs)
        print(min(vfit(i,twin)['min_flat_margin']for i in group17))
        run_batch(jobs,OUT_J/'saddle_270101_1509.csv.gz',broad,6)
    elif 'seven'in sys.argv:
        run_batch(doubles(),OUT_J/'seven_270101_1509.csv.gz',archive7,3)
    else:
        a='fine'in sys.argv
        jobs=plans(BOTH,range(15 if a else 40),31.25 if a else 62.5)
        np.random.default_rng(9157).shuffle(jobs)
        run_batch(jobs,OUT_J/('precise_270101_1509.csv.gz'if a else 'unseen_270101_1509.csv.gz'),unseen,5)
