"""Do the stair and jaw screen findings generalize across two additional starts per load?"""
from rate_270101_1542 import *
changes=[Rate('stair17',hz=17),jaw(110)]
def retest(job):
    rs=each(job,changes)
    baseline=archive[key(rs[0])]
    assert all(r['pose']==baseline['pose'] for r in rs)
    return rs
if __name__=='__main__':
    fine='fine'in sys.argv
    archive={key(r):r for r in read_data(OUT_J,'thin'if fine else 'wing')if r['arm']=='sweepV75'}
    tag='precision' if fine else 'repeats'
    jobs=plans(group17,[0],31.25) if fine else plans(group17,[1,2])
    run_jobs(jobs,tag+'_270101_1548',retest,6)

