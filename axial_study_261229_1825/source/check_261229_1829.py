"""Verify geometric bounds, original baseline and the shared pre-motion state."""
from axial_261229_1826 import ROOT, Chamber, case, mj, np, csv,json, PI
from metrics_261229_1828 import Dataset
from datetime import datetime
import sys

def shape_test(width,amplitude):
    cfg=case('probe',width,amplitude)
    s=Chamber(cfg,1,True)
    m,d=s.m,s.d
    ids=np.flatnonzero(m.geom_bodyid==m.body('wheel').id)
    rows=[]
    for dy in [-amplitude,0,amplitude]:
        d.qpos[1]=dy
        mj.mj_forward(m,d)
        coords=[]
        for geom in ids:
            j=m.geom_dataid[geom]
            start=m.mesh_vertadr[j]
            local=m.mesh_vert[start:start+m.mesh_vertnum[j]]
            coords.extend(local@d.geom_xmat[geom].reshape(3,3).T+d.geom_xpos[geom])
        lower,upper=np.min(coords,axis=0)[1],np.max(coords,axis=0)[1]
        assert abs(lower-(dy-width/2))<.0001 and abs(upper-(dy+width/2))<.0001
        assert lower>-12.55 and upper<12.7
        rows.append(dict(offset=dy,front_shoulder=float(lower+12.55),rear_plate=float(12.7-upper)))
    return rows

def compare(t):
    checks=0
    for seed in t.seeds:
        seen={}
        for k,g in t.by.items():
            c=t.variants[k]
            r=g[seed][0]
            key=(c['width'],c['mu'],c['step'],c['shake'],c['torque'],c['freq'])
            val=tuple(r[h] for h in ['start_count','initial_id','initial_z','initial_angle','initial_y'])
            assert seen.setdefault(key,val)==val,(k,seed,val,seen)
            checks+=1
    return checks
def benchmark(t):
    old={int(r['seed']):r for r in csv.DictReader((ROOT/'checks/cycles_261229_1649.csv').open()) if r['cycle']=='1' and r['variant']=='pause_long'}
    keep=['start_count','status','drops','pinch50_ms','end']
    mismatches=[]
    for seed,r in old.items():
        curr=t.by['full_fixed'][seed][0]
        if any((r[k]!=curr[k] if k=='status' else float(r[k])!=float(curr[k])) for k in keep):mismatches.append(seed)
    return dict(compared=len(old),disagreement=mismatches,keys=keep)
if __name__=='__main__':
    t=Dataset(next((ROOT/'results').glob('screen_*')))
    out=dict(previous_run=benchmark(t),screen_start_checks=compare(t),
             limits_mm={str(w):shape_test(w,a) for w,a in [(24.6,.2),(23.4,.6),(22,1.25)]})
    for key in sys.argv[1:]:
        experiment=Dataset(next((ROOT/'results').glob(key+'_*')))
        out[key+'_start_checks']=compare(experiment)
    print(out)
    with (ROOT/'checks'/datetime.now().strftime('verification_%y%m%d_%H%M.json')).open('x') as f:json.dump(out,f,indent=2)
