"""Two matched histories on the exact 16-body layout. Verify the replay against command-only solver rows."""
from pathlib import Path
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'source'))
from steps_261231_1435 import *
SELECTION=[('size00',155505),('BG1',155501),('BI1',155502)]
def select(name,seed):
    p,=[q for q in VALID if q['pill']==name and q['seed']==seed]
    assert len(p['q'])==16
    return p
def path(p):return here/f"layout_{p['pill']}_{p['seed']}_261231_1436.npz"
def collect(task):
    arm,p=task
    with tempfile.TemporaryDirectory(dir=here) as td:
        f=Path(td)/'capture_261231_1436.csv';job=(arm,p,OFF,12.5,8)
        parsed=engine.run(job,trace=f)
        old=engine.run(job) if arm!=SLIM else None
        if old is None:
            source=next((here.parents[1]/'staging_261231_1226/results').glob('extras*.csv'))
            old=[r for r in csv.DictReader(source.open())if r['design']==arm and r['signature']==p['signature']]
        assert len(old)==len(parsed)
        for x,y in zip(old,parsed):
            diff=[k for k in x if str(x[k])!=str(y[k])]
            assert not diff,(p['pill'],p['seed'],arm,diff[:5])
        raw=np.loadtxt(f,delimiter=',')
        assert raw.shape[1]==106 and np.allclose(np.diff(raw[:,0]),.005)
        print(arm,p['pill'],p['seed'],raw.shape,''.join(str(r['drops'])for r in parsed),'clean',sum(r['clean'] for r in parsed),parsed[-1]['status'],flush=True)
        return raw,parsed
if __name__=='__main__':
    if not engine.BIN.exists():compile_orbits()
    for code,seed in SELECTION:
        p=select(code,seed)
        with ThreadPoolExecutor(2) as pool:
            (t1,x),(t2,y)=pool.map(collect,[(SLIM,p),(WALK,p)])
        assert np.array_equal(t1[0,2:-8],t2[0,2:-8])
        with path(p).open('xb') as f:np.savez_compressed(f,prior=t1,walk=t2,rows=json.dumps([x,y]))
