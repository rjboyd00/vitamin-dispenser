"""Track first requests lost at the slower setting and check shared draws for every common command."""
from audit_270101_1550 import *
def compare():
    for stem in ('door','floorcheck'):
        rows=data(stem)
        for g in group(rows,lambda r:(r['tag'],r['cmd'],r['prior'])).values():
            assert len(set(r['sensor_config'] for r in g))==1
    out=[]
    for tag,seq in group(data('door'),lambda r:r['tag']).items():
        u,v,w=[r for r in seq if r['cmd']=='1']
        assert [r['variant']for r in (u,v,w)]==['long','open135','open180']
        if u['drive_ok']==v['drive_ok']:continue
        for r in (u,v):
            out.append({k:r[k] for k in 'tag case shape load rep cmd variant drive_ok outcome missed through exits_n confirmed pulses blade_N pair_end opposed_s obs_floor_peak_N obs_floor_impulse_Ns obs_release_peak_N obs_clear_at_s'.split()})
    assert len(out)==6 and all(r['through']==r['exits_n']=='1' for r in out)
    assert sum(float(r['blade_N'])>=.5 for r in out)==2 and sum(int(r['missed'])for r in out)==1
    return out
if __name__=='__main__':
    rows=compare()
    with (HERE/'exceptions_270101_1556.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

