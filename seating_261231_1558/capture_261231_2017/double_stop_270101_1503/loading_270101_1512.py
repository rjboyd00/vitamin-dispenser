"""Can an initially covered pocket reduce failed transfers? Test both start phases and jaw schedules."""
from saddle_270101_1509 import *
from stroke_270101_1508 import Jaw,Motion
arrive=Jaw('sweepV',ledge=.65,parked=0)
immediate=replace(arrive,name='sweepV75',closure=.075)
park75=replace(immediate,name='parkV75',parked=4)
bench=replace(arrive,name='parkV',parked=4)
def compare_set(job):return compare(job,[arrive,immediate,park75,bench],413000000,impl=Motion)
def observed(job):return compare(job,[arrive,immediate],476000000,impl=Motion)
def wider(job):return compare(job,[arrive,immediate],438000000,impl=Motion)
def attempt7(row):
    job=(*key(row),float(row['us']),1)
    f=next(x for x in screen if x.name==row['face'])
    return compare(job,[arrive,immediate,park75],173000000 if job[0]==8178 else 247000000,face=f,impl=Motion)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='timing':
        fn,probes=compare_set,plans(BOTH,range(10))
    elif mode=='arrival':
        fn,probes=observed,plans(BOTH,range(40))
    elif mode=='wing':
        fn,probes=wider,plans(group17,range(3))
    elif mode=='tight':
        fn,probes=observed,plans(BOTH,range(15),31.25)
    elif mode=='retry':
        fn,probes=attempt7,doubles()
    else:raise ValueError(mode)
    np.random.default_rng(152261).shuffle(probes)
    run_batch(probes,OUT_J/f'{mode}_270101_1512.csv.gz',fn,5)
