"""Paired V-pocket tolerance study. Keep pose generation fixed through changes to the sensors."""
from loading_270101_1512 import *
class SlowMotion(Motion):
    latency=5.
corners=[immediate,
    replace(immediate,name='roomy',crown=17.60-BASE,bot=3.435,top=3.435),
    replace(immediate,name='snug',crown=17.80-BASE,bot=3.335,top=3.335)]
def challenge(job):
    out=[]
    for factor,cls in [(1,Motion),(2,SlowMotion)]:
        shifted=(*job[:-1],factor)
        panels=[Jaw('base',crown=0.)]+corners
        rows=compare(shifted,panels,536000000,impl=cls)
        for row in rows:
            assert row['latency_ms']==cls.latency
            if factor==2:row['arm']+='_noisy'
        out.extend(rows)
    assert len({r['pose']for r in out})==1
    return out
if __name__=='__main__':
    probes=plans(BOTH+[10429],range(10))
    np.random.default_rng(1503775).shuffle(probes)
    run_batch(probes,OUT_J/'drift_270101_1518.csv.gz',challenge,4)
