"""Capture a matched reversal layout. Check both traces against all archived fields."""
from pathlib import Path
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'source'))
from combine_261231_1459 import *
ZERO,SHIFT=COMBO[:2]
p,=[q for q in MATCHED if q['seed']==155621 and q['pill']=='BJ1']
assert len(p['q'])==16
dest=here/'reversal_layout_261231_1502.npz'
def collect(arm):
    with tempfile.TemporaryDirectory(dir=here) as td:
        f=Path(td)/'trace_261231_1502.csv'
        x=engine.run((arm,p,OFF,12.5,8),trace=f)
        old=[r for r in records('common' if arm==ZERO else 'combined') if r['design']==arm and r['signature']==p['signature']]
        assert len(x)==len(old)==(8 if arm==ZERO else 4)
        for a,b in zip(x,old):
            diff=[k for k in b if str(a[k])!=b[k]]
            assert not diff,(arm,a['turn'],diff)
        t=np.loadtxt(f,delimiter=',')
        assert t.shape[1]==106 and np.allclose(np.diff(t[:,0]),.005)
        print(arm,t.shape,len(old[0]),[a['drops'] for a in x],flush=True)
        return t,x
if __name__=='__main__':
    if not engine.BIN.exists():compile_orbits()
    with ThreadPoolExecutor(2) as pool:
        (t1,x),(t2,y)=pool.map(collect,[ZERO,SHIFT])
    assert np.array_equal(t1[0,2:-8],t2[0,2:-8])
    assert np.array_equal(t1[:min(len(t1),len(t2)),-8:-4],t2[:min(len(t1),len(t2)),-8:-4])
    with dest.open('xb') as f:np.savez_compressed(f,prior=t1,walk=t2,rows=json.dumps([x,y]))
