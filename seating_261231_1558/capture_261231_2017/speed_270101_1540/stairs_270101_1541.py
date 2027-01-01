"""Unaltered interlocks. Compare changing only crank speed at identical starting conditions."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'double_stop_270101_1503'))
from loading_270101_1512 import *
from landings_270101_1526 import Six
from settle_270101_1450 import valid
from collections import defaultdict
D=Path(__file__).resolve().parent
def read_data(directory,stem):
    with gzip.open(next(directory.glob(stem+'_*.csv.gz')),'rt')as f:return list(csv.DictReader(f))
def fixed(job,hz):
    arm='stair'+str(hz)
    p=replace(immediate,name=arm)
    r,=compare(job,[p],438000000,ctrl=replace(guarded,hz=hz),impl=Motion)
    return r
def screen_job(job):
    rows=[fixed(job,hz) for hz in (12,14,16,17)]
    assert len(set(r['pose']for r in rows))==1
    return rows
def run_jobs(jobs,name,fn,workers):
    np.random.default_rng(781301).shuffle(jobs)
    run_batch(jobs,D/(name+'.csv.gz'),fn,workers)
if __name__=='__main__':
    run_jobs(plans(group17,[0]),'stairs_270101_1541',screen_job,7)

