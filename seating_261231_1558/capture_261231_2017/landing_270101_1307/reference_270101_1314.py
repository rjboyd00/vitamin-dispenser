"""Fixed reference calibration test. No concurrent hardware changes."""
from slope_270101_1313 import *
def section(panel):
    return (assignment,62.5,90000000) if panel==1 else (hold,31.25,100000000)
def archive(panel):
    tag,field,want=('shared','fixed','True') if panel==1 else ('holdout','option','shared')
    path,=(here.parent/'clutch_270101_1243').glob(tag+'_*.csv.gz')
    with gzip.open(path,'rt')as stream:
        data={r['seed']:r for r in csv.DictReader(stream)if r[field]==want}
    assert len(data)==432
    return data
def validate(rows,base):
    for r in rows:
        q=base[str(r['seed'])]
        assert all(str(r[k])==q[k]for k in ('case','load','rep','us','pose','stress','delay','dx','dz','left_bias','right_bias'))
        if r['arm']=='reference':
            assert all(str(r[k])==q[k]for k in set(r)&set(q)-{'arm'})
    return rows
def calibrated(job):
    i=job[0]
    panel=1 if i in assignment else 2
    models,us,offset=section(panel)
    assert us==job[3] and i in models
    rows=matched(job,(ref,),models,offset)
    return validate(rows,old[panel])
if __name__=='__main__':
    old={p:archive(p)for p in (1,2)}
    alljobs=[plans(models,range(4),us)for models,us,_ in map(section,(1,2))]
    run_batch([j for pair in zip(*alljobs)for j in pair],'calibration_270101_1314.csv.gz',calibrated,4)

