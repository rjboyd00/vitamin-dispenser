"""One independent, unranked start per case in the integrated baseline."""
import os
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
from plan_261231_1622 import *
import csv,multiprocessing as mp
from datetime import datetime

def checkout(i):
    scene=setup(i,'line-wing','solo',0)
    rng=80000000+i
    code,q,d=scene.motion(rng,'solo')
    row=score(scene,code,q,d)
    assert len(q)>0 and d[5]==0
    return dict(case_id=i,shape_id=scene.cases[0]['id'],seed=rng,frames=len(q),raw=row.tobytes().hex(),**decode(row))

if __name__=='__main__':
    os.nice(9)
    path=HERE/('checkout_'+datetime.now().strftime('%y%m%d_%H%M')+'.csv')
    print(path)
    start=time.monotonic()
    order=np.random.default_rng(760405).permutation(COUNT).tolist()
    with mp.get_context('spawn').Pool(10) as pool,path.open('x') as f:
        for j,row in enumerate(pool.imap_unordered(checkout,order,chunksize=5)):
            if not j:w=csv.DictWriter(f,row.keys());w.writeheader()
            w.writerow(row)
            if j%250==0:
                f.flush()
                print(j+1,round(time.monotonic()-start,3),flush=True)
    with path.open()as f:rows=list(csv.DictReader(f))
    assert len(rows)==COUNT and sorted(int(r['case_id'])for r in rows)==list(range(COUNT))
    print('checked',len(rows),len(set(r['shape_id'] for r in rows)))
