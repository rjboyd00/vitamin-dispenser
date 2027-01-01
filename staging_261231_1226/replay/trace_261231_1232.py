"""Generate two traces from the same first held layout and verify all eight commands."""
from screen_261231_1232 import *
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
def collect(job):
    p,a,b=next(matched())
    assert p['pill']=='BI1' and p['seed']==155501 and len(p['q'])==16
    arm,arch=(FIX,a) if job==0 else (SENSE,b)
    with TemporaryDirectory(dir=home) as directory:
        f=Path(directory)/'raw_261231_1232.csv'
        result=run((arm,p,OFF,12.5,8),trace=f)
        assert len(result)==len(arch)==8
        for r,old in zip(result,arch):
            diff=[key for key in old if str(r[key])!=old[key]]
            assert not diff,(r['turn'],arm,diff[:10])
        raw=np.loadtxt(f,delimiter=',')
        assert np.allclose(np.diff(raw[:,0]),.005)
        print(arm,'matched',len(result),len(arch[0]),raw.shape,flush=True)
        return raw
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:t=list(pool.map(collect,range(2)))
    np.savez_compressed(home/'positions_261231_1232.npz',fixed=t[0],coupled=t[1])
