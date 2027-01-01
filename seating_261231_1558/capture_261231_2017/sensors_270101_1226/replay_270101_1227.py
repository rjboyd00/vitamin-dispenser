"""Save pre-turn sample windows and cross-check historical response categories."""
from pathlib import Path
import csv,sys,gzip,json,os
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
T=D.parent/'throat_270101_1212'
sys.path.insert(0,str(T))
from check_270101_1217 import *
from trace_270101_1212 import mesh
def part(m,i):
    g=m.geom(i)
    return dict(id=i,b=int(g.bodyid[0]),kind=int(g.type[0]),v=mesh(m,i).round(7).tolist())
def run(row):
    i=int(row['case']);rep=int(row['rep']);us=float(row['us']);load=row['load'];variant=row['arm']
    s=Study(i,load,variant,us)
    n=s.n;m=s.model
    key=seed(i,load,rep)
    log.rows=[]
    code,t,st=s.motion(key,load)
    r=decode(score(s,code,t,st))
    assert all(row[k]==str(x if x is not None else '')for k,x in {**r,**log.rows[0]}.items())
    samples=[]
    if not code:
        for j in range(155,161):
            s.data.qpos[:]=t[j];mj.mj_kinematics(m,s.data)
            a=np.column_stack((s.data.xpos,s.data.xquat)).round(7)
            assert abs(10.1+a[6,0]-a[5,0]-float(row['gap_160']))<.00051 or j!=160
            samples.append(a.tolist())
    return dict(row=row,poses=samples)
if __name__=='__main__':
    for i in (2074,9013):
        for arm in ('stock','spacer','shelf','inside'):
            s=Study(i,'pile',arm,125)
            with gzip.open(D/f'geom_{i}_{arm}_270101_1227.json.gz','wt')as f:
                json.dump([part(s.model,i)for i in range(s.model.ngeom)],f,separators=(',',':'))
    rows=[]
    for us in [625,1250]:
        rows.extend(x for x in csv.DictReader(gzip.open(T/f'check_{us}_270101_1217.csv.gz','rt'))if x['arm']=='shelf' and (us==1250 or x['load']=='pile'and int(x['rep'])in (4,7,13)))
    print(len(rows))
    with ThreadPoolExecutor(2)as pool,(D/'starts_270101_1227.jsonl').open('w')as f:
        for j,r in enumerate(pool.map(run,rows)):
            f.write(json.dumps(r,separators=(',',':'))+'\n');f.flush()
            if j%10==0:print('Verified',j+1)
