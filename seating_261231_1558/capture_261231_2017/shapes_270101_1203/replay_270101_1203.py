"""Run film 081 at the exact launch settings of each original shape film."""
from pathlib import Path
import os,sys,json,gzip,csv
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
C=D.parent;T=C/'tipping_270101_1132'
os.chdir(C)
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
sys.path[:0]=[str(C/n)for n in ['tipping_270101_1132','restore_270101_1132/guide_270101_0147','restore_270101_1132/junction_270101_0121','lead_270101_0052','guide_270101_0024','comb_261231_2350','crank_261231_2320','follower_261231_2247','start_261231_2229','orient_261231_2202','loads_261231_2125','actuation_261231_2058','../discharge_261231_1933','.']]
import record_270101_1146 as r
pl=json.loads((T/'playlist_270101_1145.json').read_text())
def old(meta):
    with gzip.open(r.recordings/(Path(meta['path']).stem+'.json.gz'),'rt')as f:return json.load(f)
arm,rep,idx,ax,brake,ref,us,load=r.jobs[80][1]
assert arm.name=='coast' and rep==602 and idx==9013 and us==125 and load=='pile'
assert len(pl[133:])==22
print(arm,brake,ax,flush=True)
def task(q):
    i=q['case'];name=q['key']
    assert q['checked']and q['seed']==rep and q['count']==5 and q['us']==us
    a=r.capture(arm,rep,i,ax,brake,ref,us,load);b=old(q)
    assert a['pose']==q['pose']==b['pose'] and a['id']==b['id']==f'x{i}_pile_602'
    assert a['frames'][0][1][12:]==b['frames'][0][1][12:]
    if i==9013:
        assert a==old(pl[80])
        assert b==old(pl[115])
    target=f"coast_{q['num']:03d}_{name}_270101_1203"
    with gzip.open(D/(target+'.json.gz'),'wt',compresslevel=1)as f:json.dump(a,f,separators=(',',':'),allow_nan=False)
    row=dict(shape=name,case=i,repeat=rep,load=load,step_us=us,pose=a['pose'],tag=a['id'],coast_path=target+'.mp4',long_path='../'+T.name+'/'+q['path'],source_clip=q['num'])
    for key,rec in [('coast',a),('long',b)]:
        row.update({key+'_'+k:rec[k] for k in ('outcome','screen','confirmed','through','trigger','nsteps')})
        row[key+'_last_ms']=rec['frames'][-1][0]
    print(name,i,a['outcome'],b['outcome'],flush=True)
    return row
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:rows=list(pool.map(task,pl[133:]))
    (D/'trials_270101_1203.json').write_text(json.dumps(rows,indent=1))
