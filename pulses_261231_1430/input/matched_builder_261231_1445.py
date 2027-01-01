"""Generate the large-capsule reserve without using feeder outcomes."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import csv, json, hashlib, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE.parents[1]/'stairs_261231_0101'/'input'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ARCHIVE))
from rail_packs_261231_0101 import clean_pack,np,mj

VALIDATION=range(155621,155625)
RESERVE=()
SEEDS=tuple(VALIDATION)+tuple(RESERVE)
def role(seed):
    assert seed in SEEDS
    return 'validation' if seed in VALIDATION else 'reserve'
def main():
    tag=sys.argv[1] if len(sys.argv)>1 else datetime.now().strftime('%y%m%d_%H%M')
    db=[json.loads(p.read_text()) for p in sorted(ARCHIVE.glob('*.json'))]
    db.append(json.loads((HERE.parents[1]/'staging_261231_1226'/'input'/'reserve_261231_1226.json').read_text()))
    db.append(json.loads((HERE/'fresh_pulses_261231_1430.json').read_text()))
    old=[p for d in db for p in d['packs']]
    assert len(old)==756 and not set(SEEDS).intersection(p['seed'] for p in old)
    profiles=json.loads((ARCHIVE/'fresh_261230_1114.json').read_text())['configs']['G140-L04']
    profiles={k:c for k,c in profiles.items() if c['drum']=='H24'}
    assert len(profiles)==6
    jobs=[(cfg,s) for s in SEEDS for cfg in profiles.values()]
    with ProcessPoolExecutor(max_workers=2) as pool:
        packs,checks=map(list,zip(*pool.map(clean_pack,jobs)))
    assert len(packs)==len({(p['seed'],p['pill']) for p in packs})==24
    assert len({p['signature'] for p in packs+old})==len(packs+old)
    assert [p['seed'] for p in packs]==[s for s in SEEDS for _ in profiles]
    for p,r in zip(packs,checks):
        r['split']=role(p['seed'])
        assert p['signature']==r['signature']
        q=np.array(p['q_before_offset'])
        assert hashlib.sha256(q.tobytes()).hexdigest()==p['signature']
        c=profiles[p['pill']]
        q[:,:3]+=c['offset']
        assert np.array_equal(q,np.array(p['q']))
        assert all(c[k]==p[k] for k in ('diameter','length','mass','drum'))
    def centers(pl):
        return {tuple(np.round(q[:3],7)) for p in pl for q in p['q']}
    assert len(centers(packs))==sum(len(p['q']) for p in packs)
    assert centers(packs).isdisjoint(centers(old))
    print('centers prior and new',len(centers(old)),len(centers(packs)))
    print('fill counts under 16',[(p['seed'],p['pill'],len(p['q'])) for p in packs if len(p['q'])!=16])
    dest=HERE/f'matched_piles_{tag}.json'
    with dest.open('x') as f:
        json.dump(dict(packs=packs,validation_seeds=list(VALIDATION),reserve_seeds=list(RESERVE),mujoco=mj.__version__,numpy=np.__version__),f,allow_nan=False)
    with (HERE/f'matched_checks_{tag}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0])
        w.writeheader()
        w.writerows(checks)
    print(dest,len(packs),hashlib.sha256(dest.read_bytes()).hexdigest())
    for k in ('retained','fixture_max_penetration_mm','world_min_tip_z_mm','world_max_tip_z_mm','mujoco_warnings'):
        print(k,min(r[k] for r in checks),max(r[k] for r in checks))
if __name__=='__main__':main()
