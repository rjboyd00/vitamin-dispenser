"""Match original observer for true control. A different velocity multiplication order is retained for sensitivity."""
from coupling_270101_1447 import *
ledger={r['seed']:r for r in chosen()}
def audit_job(job):
    i=job[0]
    off=173000000 if i in E else 121000000 if i in C else 146000000
    rows=trials(job,Narrow,off,[ref,damped])
    a=rows[0];b=ledger[str(a['seed'])]
    if float(b['us'])==job[3]:
        diff=[k for k in b if b[k]!=('' if a[k] is None else str(a[k]))]
        assert not diff,(a['seed'],diff)
    return rows
if __name__=='__main__':
    jobs=[(*key(r),us,1)for r in chosen()for us in (62.5,31.25,15.625)]
    np.random.default_rng(12458).shuffle(jobs)
    run_batch(jobs,folder/'recheck_270101_1453.csv.gz',audit_job,4)
