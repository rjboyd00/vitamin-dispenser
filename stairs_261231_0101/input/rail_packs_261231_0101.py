"""Reproduce twelve disjoint packing seeds without using any feeder outcomes."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import csv, hashlib, json, sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'feeding_261230_1529'/'input'
sys.path.insert(0,str(OLD))
from pack_holdout_261230_1530 import pack,mj,np
SEEDS=range(155401,155413)
PRIOR=['benchmark_261230_1110','fresh_261230_1114','extended_261230_1443','holdout_261230_1530']

def poses(p):
    q=np.array(p['q'])
    return tuple(sorted(tuple(np.round(a[:3],7)) for a in q))

def clean_pack(job):
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        p,v=pack(job)
        assert not warnings,warnings
        return p,dict(v,mujoco_warnings=len(warnings))
    finally:
        mj.set_mju_user_warning(old)

def main():
    prior=[json.loads((OLD/f'{s}.json').read_text()) for s in PRIOR]
    previous=[p for d in prior for p in d['packs']]
    previous+=json.loads((HERE.parents[1]/'inlet_study_261231_0017/input/validation_261231_0017.json').read_text())['packs']
    assert len(previous)==420 and set(SEEDS).isdisjoint(p['seed'] for p in previous)
    profiles=prior[1]['configs']['G140-L04']
    assert len(profiles)==12
    jobs=[(c,seed) for seed in SEEDS for c in profiles.values()]
    with ProcessPoolExecutor(max_workers=2) as pool:
        packs,checks=map(list,zip(*pool.map(clean_pack,jobs)))
    assert len(packs)==144 and len({(p['seed'],p['pill']) for p in packs})==144
    for key in [lambda p:p['signature'], poses]:
        cur={key(p) for p in packs}
        assert len(cur)==144 and cur.isdisjoint(key(p) for p in previous)
    for p in packs:
        q=np.array(p['q_before_offset'])
        assert hashlib.sha256(q.tobytes()).hexdigest()==p['signature']
        assert all(p[k]==profiles[p['pill']][k] for k in ('drum','diameter','length','mass'))
        assert all(p[k]==r[k] for r in prior[-1]['packs'] if r['pill']==p['pill'] for k in ('drum','diameter','length','mass'))
    assert all(sum(p['drum']==d for p in packs)==72 for d in ['H22','H24'])
    assert all(sum(p['seed']==seed for p in packs)==12 for seed in SEEDS)
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=HERE/f'rail_fills_{stamp}.json'
    with out.open('x') as f:
        json.dump(dict(packs=packs,mujoco=mj.__version__,numpy=np.__version__),f,allow_nan=False)
    with (HERE/f'packing_checks_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0])
        w.writeheader()
        w.writerows(checks)
    print(out,len(packs),'new against',len(previous))
    for k in ('retained','fixture_max_penetration_mm','world_min_tip_z_mm','world_max_tip_z_mm','mujoco_warnings'):
        print(k,min(v[k] for v in checks),max(v[k] for v in checks))
if __name__=='__main__': main()
