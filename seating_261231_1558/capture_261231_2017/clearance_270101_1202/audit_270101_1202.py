"""Rebuild passive geometry only. Compare sensor electronics against recorded hashes."""
import os,sys,csv,json,gzip,hashlib
from pathlib import Path
from collections import defaultdict,Counter
from math import pi
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
os.chdir(ROOT)
paths=['tipping_270101_1132','restore_270101_1132/guide_270101_0147','restore_270101_1132/junction_270101_0121','guide_270101_0024','lead_270101_0052','comb_261231_2350','crank_261231_2320','follower_261231_2247','start_261231_2229','orient_261231_2202','loads_261231_2125','actuation_261231_2058']
sys.path[:0]=[str(ROOT)]+[str(ROOT/p) for p in paths]
from rollers_270101_1135 import relabel,getrig,rollers,AXES,check,np,mj

def electronics(row):
    key=int(row['unit'])
    rng=np.random.default_rng(178740+key)
    c=np.zeros((16,6))
    c[:,:2]=rng.uniform(-.12,.12,(16,2))
    c[:,2]=rng.uniform(.73,1.,16)
    c[:,3]=rng.uniform(.44,.56,16)
    c[:,4]=rng.integers(0,4,16)
    c[:,5]=.001
    c[15,0]*=.75
    rng=np.random.default_rng(31030000+key*30+int(row['prior']))
    t=np.empty((4300,16,2))
    t[:,:,0]=rng.normal(size=(4300,16))
    t[:,:,1]=rng.random((4300,16))
    assert hashlib.sha256(c.tobytes()+t[360:660,12:14].tobytes()).hexdigest()[:20]==row['sensor_config']
    return c

def geometry(first):
    q=relabel(getrig(rollers[0],AXES[0],int(first['case']),first['load'],int(first['rep']),62.5))
    m=q.model
    for k,v in check(q).items(): assert abs(float(first[k])-v)<.0001,(k,v,first[k])
    for name in ['roller','shoe','floor','stop','side-1','side1','blade','track','roof']:
        g=m.geom(name)
        assert (g.contype[0],g.conaffinity[0])==(2,1)
    assert np.all(m.body_mass[7:11]==10000)
    s=q.pocket.L+1.05
    stop=m.geom('stop')
    edge=stop.pos[1]-stop.size[1]+.8
    nose=m.body('orienter').pos.copy()
    rot=np.empty(9)
    mj.mju_quat2Mat(rot,m.geom('roller').quat)
    axis=rot.reshape(3,3)[:,2]
    # Extrapolate the rotor centreline downstream to the midplane of the blade at rest.
    blade=m.geom('blade')
    z=nose[2]+(blade.pos[1]-nose[1])*axis[2]/axis[1]
    reach=blade.pos[2]+blade.size[2]
    low=blade.pos[2]-blade.size[2]-(q.pocket.H-.1)
    p=m.geom('shoe')
    zpad=nose[2]+(p.pos[1]-nose[1])*axis[2]/axis[1]
    return dict(stroke_mm=s,speed_mm_s=pi*s/.180,accel_m_s2=pi*pi*s/(2*.09**2*1000),
                margin_mm=s-edge,blade_sweep_at_rest=int(low<=z<=reach),shoe_at_rest=int(abs(zpad-p.pos[2])<=p.size[2]),
                axis_at_blade_mm=z,blade_min_mm=low,blade_max_mm=reach)
def main():
    with gzip.open(ROOT/paths[0]/'repeat_270101_1139.csv.gz','rt') as f: rows=list(csv.DictReader(f))
    tags=defaultdict(list)
    for row in rows:
        assert row['variant']=='long' and float(row['us'])==62.5
        tags[row['tag']].append(row)
    summary=[]
    for tag,group in tags.items():
        r=group[0]
        e=electronics(r)
        for later in group[1:]:assert np.array_equal(e,electronics(later))
        passed=int(len(group)==int(r['wanted']) and all(x['screen']=='1' for x in group))
        summary.append(dict(tag=tag,case=r['case'],shape=r['shape'],unit=r['unit'],full_pass=passed,
                            max_lag_ms=int(e[1:4,4].max()),**geometry(r)))
    for part in [summary,[x for x in summary if x['full_pass']]]:
        print('runs',len(part),'units',len(set(i['unit'] for i in part)), 'gate lag',Counter(x['max_lag_ms'] for x in part))
        for field in ['stroke_mm','speed_mm_s','accel_m_s2','margin_mm','blade_sweep_at_rest','shoe_at_rest','axis_at_blade_mm']:
            vals=[x[field] for x in part]
            print(field,round(min(vals),4),round(max(vals),4), 'count',sum(vals) if field.endswith('rest') else '')
    print('verified hashes',len(rows),'models',len({r['case'] for r in summary}))
    if '--save' in sys.argv:
        with (HERE/'checks_270101_1202.csv').open('x',newline='') as out:
            w=csv.DictWriter(out,fieldnames=summary[0].keys());w.writeheader();w.writerows(summary)
if __name__=='__main__':main()

