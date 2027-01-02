"""Numerical sensitivity on specific out-of-size failure launches only."""
from challenge_270101_1611 import *
cases=[(7413,2),(12118,2),(12769,0)]
if __name__=='__main__':
    jobs=[(i,'pile',rep,us,1)for us in [62.5,31.25,15.625]for i,rep in cases]
    run_batch(jobs,CELL/'focus_270101_1611.csv.gz',stress,4)

