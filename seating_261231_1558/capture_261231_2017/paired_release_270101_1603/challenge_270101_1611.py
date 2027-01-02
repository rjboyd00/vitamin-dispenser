"""Intentional out-of-family trials. Never pool these with the thin panel."""
from compare_270101_1605 import *
small=[2946,5667,7413,5842,131,6020,361,12118,7855,7591,5178,9323,3623,5935]
odd=[i for i,r in enumerate(lib.cases)if i>=12717 and r['length_mm']<15.2 and r['width_mm']<6.7 and r['thickness_mm']<3.9]
assert len(odd)==18 and not set(odd)&set(group17)
def stress(job):return paired(job,off=645300000)
if __name__=='__main__':
    jobs=plans(small+odd,range(3))
    np.random.default_rng(103323).shuffle(jobs)
    run_batch(jobs,CELL/'risk_270101_1611.csv.gz',stress,6)

