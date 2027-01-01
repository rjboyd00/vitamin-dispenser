"""Same motion commands between variants except the identified control settings."""
from interlock_270101_1229 import *
from dataclasses import replace
from fingers_270101_1231 import Setback,Back,Study,run_job
noRock=replace(signal,name='no_rock',wiggle=0)
noBrake=replace(signal,name='no_brake',coast=0)
curtain=replace(signal,name='three',sides=True)
simple=replace(curtain,name='three_no_rock',wiggle=0)
noRetry=replace(curtain,name='three_single_try',wiggle=0,tries=0)
def split(job):return run_job(job,[Study],[noRock,noBrake,curtain,simple,noRetry])
def safety(job):return run_job(job,[Setback,Back],[simple])
def jobs(us,stress=1):
    return [(i,l,r,us,stress) for i in [2074,9013]for l in ['pile','last2']for r in range(4,24)]
if __name__=='__main__':
    batch(jobs(62.5),'variants_270101_1232.csv.gz',split,3)
    batch(jobs(62.5),'hardware_270101_1232.csv.gz',safety,3)
