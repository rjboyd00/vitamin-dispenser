"""Same poses, controls, damping, and friction. Factorial perturbation of contact time constants."""
from map_270101_1307 import *
def choose():
    # For each insert and each panel, sample four different models independent of original outcome.
    rng=np.random.default_rng(1309001)
    rows=[q for q in collect() if q['option']=='shared']
    sampled=[]
    for label in ['screen','holdout']:
        for target in ('2074','9013','7962'):
            block=[q for q in rows if q['panel']==label and q['insert']==target]
            models=sorted(set(q['case'] for q in block))
            for load,case in zip(['pile','pile','last2','solo'],rng.choice(models,4,replace=False)):
                q,=[q for q in block if q['case']==case and q['load']==load and q['rep']==str(0)]
                sampled.append(q)
    assert len(sampled)==24
    return sampled,[q for q in rows if q['pinch_flag']=='True' and q not in sampled]
if __name__=='__main__':
    sampled,fault=choose()
    jobs=[(r,m) for r in sampled for m in ('reference','half_pair','half_wall','half_all')]
    execute(jobs,'paired_270101_1309.csv')
    execute([(r,m)for r in fault for m in ('half_pair','half_all')],'pinches_270101_1309.csv')
