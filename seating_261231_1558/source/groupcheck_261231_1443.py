"""Refine the force bookkeeping only. Synchronized wings now have separate contact groups."""
from compare_261231_1437 import *
def separate():
    engine.BIN=ROOT/'build/separate_261231_1443'
    src=(ROOT/'source/orbits_261231_1433.cpp').read_text()
    needle='pos[4]=pos[3]*(-1.);vel[4]=vel[3]*(-1.);'
    assert src.count(needle)==1
    src=src.replace(needle,'pos[4]=pos[3];vel[4]=vel[3];')
    subprocess.run(['c++','-O3','-std=c++17','-I',str(ROOT/'source'),'-x','c++','-','-o',str(engine.BIN)],input=src,text=True,check=True)
    # Move the second wing to separate force bookkeeping, retaining a common trajectory.
    settings[SLIM]=Pulse(False,True)
    engine.shape.cache_clear();engine.walls.cache_clear()
    assert [o['move'] for o in engine.shape(SLIM,'H24') if o['id']>=130]==[3,4]
def compare():
    ref=[r for tag in ['phase','fresh'] for r in records(tag) if r['design']==SLIM]
    alt=records('separate')
    fixed={(r['signature'],r['turn']):r for r in ref}
    assert len(ref)==len(alt)==len(fixed)
    allowed={'feed_peak_N','feed_ms','startup_ms','pinch_ms','peak_opposed_N','clean','ordered'}
    delta=Counter()
    for r in alt:
        old=fixed[r['signature'],r['turn']]
        diff={k for k in old if r[k]!=old[k]}
        assert diff<=allowed,diff
        delta.update(diff)
    print('Commands replayed',len(ref),'changed columns',delta)
if __name__=='__main__':
    if 'verify' in sys.argv:compare()
    else:
        separate()
        execute('separate',[SLIM],VALID+HOLD,workers=5)
