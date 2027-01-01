"""Recover the 5 ms trace only for fills with a complete empty turn; check against the original archive."""
from pathlib import Path
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import subprocess
here=Path(__file__).resolve().parent
study=here.parents[1]/'staging_261231_1226'
sys.path.insert(0,str(study/'source'))
from families_261231_1232 import *
ts=[r for r in records('extras') if r['design']==SLIM]
assert len(ts)==375 and all(r['case']==OFF and r['us']=='12.5' and r['cycles']=='8' for r in ts)
by={key[0]:g for key,g in group(ts,'signature').items()}
work=[p for p in VALID if any(map(empty,by[p['signature']]))]
assert len(work)==15 and sum(map(empty,ts))==40
def recover(p):
    key=p['signature']
    with tempfile.TemporaryDirectory(dir=here) as td:
        f=Path(td)/'trace_261231_1431.csv'
        new=run((SLIM,p,OFF,12.5,8),f)
        old=by[key]; assert len(old)==len(new)==8
        for r,x in zip(new,old):
            diff=[k for k in x if x[k]!=str(r[k])]
            assert not diff,(p['pill'],p['seed'],r['turn'],diff[:5])
        raw=np.loadtxt(f,delimiter=',')
        assert raw.shape[1]==2+6*len(p['q'])+8
        assert np.allclose(np.diff(raw[:,0]),.005)
        print(p['pill'],p['seed'],'match',len(new),len(old[0]),raw.shape,flush=True)
        return key,raw
if __name__=='__main__':
    if not engine.BIN.exists():
        engine.BIN=here/'solver_261231_1431'
        subprocess.run(['c++','-std=c++17','-O3',str(study/'source'/'validation_261231_1232.cpp'),'-o',str(engine.BIN)],check=True)
    with ThreadPoolExecutor(3) as pool:traces=dict(pool.map(recover,work))
    with (here/'motion_261231_1431.npz').open('xb') as f:np.savez_compressed(f,**traces)
