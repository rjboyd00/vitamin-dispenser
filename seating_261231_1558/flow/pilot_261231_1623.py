import os
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
from plan_261231_1622 import *
import multiprocessing as mp
from datetime import datetime
import csv,collections
def test(job):
    c,name,load,rep=job
    row=dict(case_id=c,name=name,load=load,seed=seed(c,load,rep))
    for step in (250,125):
        start=time.monotonic()
        s=setup(c,name,load,rep,step/1e6)
        cc,x,d=s.motion(row['seed'],load)
        assert cc in (0,-1,-40) and len(x)>0 and d[5]==0,(job,cc,d)
        out=score(s,cc,x,d)
        row.update({str(step)+'_'+k:v for k,v in decode(out).items()})
        row[str(step)+'_s']=round(time.monotonic()-start,5)
        if step==250:
            cc2,x2,d2=s.motion(row['seed'],load)
            assert cc==cc2 and np.array_equal(x,x2) and np.array_equal(d,d2),job
    return row
if __name__=='__main__':
    ids=[12519,2074,12505,3661,5061,10453,min(catalog().cases,key=lambda r:r['thickness_mm'])['case_id']]
    todo=[(ids[(j*3+i)%len(ids)],name,load,83+i) for j,name in enumerate(NAMES) for i,load in enumerate(LOADS)]
    out=HERE/('pilot_'+datetime.now().strftime('%y%m%d_%H%M')+'.csv')
    print(out,len(todo),flush=True)
    with mp.get_context('spawn').Pool(5) as pool,out.open('x') as f:
        for i,row in enumerate(pool.imap_unordered(test,todo)):
            if not i:w=csv.DictWriter(f,row.keys());w.writeheader()
            w.writerow(row);f.flush()
    print('complete',flush=True)
