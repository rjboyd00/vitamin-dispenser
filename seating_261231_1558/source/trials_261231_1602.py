"""Run a matched group. Preserve all poses and unrounded solver diagnostics for every start."""
from common_261231_1452 import *
from loader_261231_1601 import BIN,compile_solver
from pathlib import Path
import tempfile,os
engine.BIN=BIN
ORIGINAL=QUARTER
PAST=ROOT.parent/'pulses_261231_1430'
def run_saved(task,folder):
    name,p,_,us,n=task
    target=folder/f"{name}__{p['seed']}.npz"
    if target.exists():
        with np.load(target,allow_pickle=False) as z:
            g=json.loads(str(z['rows']))
            assert json.loads(str(z['pack']))==p
            assert g[0]['design']==name and g[0]['us']==us and g[0]['cycles']==n
            assert json.loads(str(z['parts']))==json.loads(json.dumps(shape(name,'H24')))
            return g
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as td:
        raw=Path(td)/'raw'
        g=engine.run(task,trace=raw)
        assert g[0]['initial_mm']==0,(task[0],task[1]['seed'],g[0]['initial_mm'])
        assert all(r['status'] in ('complete','stall') and (r['status']=='stall' or r['guard_deg']>=45) for r in g)
        t=np.loadtxt(raw,delimiter=',')
        assert t.shape[1]==len(p['q'])*6+11 and np.allclose(np.diff(t[:,0]),.005)
        assert 0<=g[-1]['end_s']-t[-1,0]<.00501
        saved=Path(td)/'record.npz'
        np.savez_compressed(saved,t=t[:,:-1].astype(np.float32),slide=t[:,-1].astype(np.float32),rows=json.dumps(g),parts=json.dumps(shape(name,'H24')),pack=json.dumps(p))
        os.rename(saved,target)
        return g

def run_many(tag,names,packs,us=12.5,cycles=8,workers=12):
    assert len(set(p['seed']for p in packs))==len(packs)
    assert len(names)==len(set(names)) and not list((ROOT/'results').glob(tag+'_2*.csv'))
    if not BIN.exists():compile_solver()
    dest=ROOT/'results'/f'{tag}_{stamp()}.csv'
    folder=ROOT/'traces'/tag;folder.mkdir(parents=True,exist_ok=True)
    plan=jobs(names,packs,OFF,us,cycles)
    for a in names:engine.walls(a,'H24')
    start=time.monotonic()
    print(dest,len(plan),flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as td,ThreadPoolExecutor(workers) as pool:
        f=Path(td)/'rows'
        with f.open('x',newline='')as out:
            for i,group in enumerate(pool.map(lambda task:run_saved(task,folder),plan),1):
                if i==1:
                    w=csv.DictWriter(out,fieldnames=list(group[0]));w.writeheader()
                w.writerows(group);out.flush()
                if i%24==0 or i==len(plan):print(tag,i,round(time.monotonic()-start,1),flush=True)
        os.rename(f,dest)
    return dest
