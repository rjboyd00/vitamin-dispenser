"""Build independent bottle piles. No results from any feeder enter this step."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import csv, hashlib, json, sys
import mujoco as mj
import numpy as np
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'source/reference_261230_1113/source'))
from batch_261229_2305 import CheckedBottle

SEEDS = range(155201,155207)
def pack(job):
    profile, seed = job
    bottle = CheckedBottle(dict(profile,step=.00025,mu=.30))
    q = bottle.pack(seed)
    assert q.ndim==2 and q.shape[1]==7 and 5<=len(q)<=16
    assert np.isfinite(q).all() and np.max(abs(np.linalg.norm(q[:,3:],axis=1)-1))<1e-10
    world = q.copy()
    world[:,:3] += profile['offset']
    digest = hashlib.sha256(q.tobytes()).hexdigest()
    saved = dict(seed=seed, pill=profile['pill'], drum=profile['drum'], q=world.tolist(),
                 q_before_offset=q.tolist(), signature=digest, diameter=profile['diameter'],
                 length=profile['length'], mass=profile['mass'])
    w,x,y,z = q[:,3:].T
    radius = profile['diameter']/2
    half = profile['length']/2-radius
    ext = radius + half*abs(1-2*(x*x+y*y))
    check = dict(seed=seed, pill=profile['pill'], drum=profile['drum'], retained=len(q),
                 fixture_max_penetration_mm=max(0.,-min(bottle.d.contact.dist,default=0.)),
                 world_min_tip_z_mm=np.min(world[:,2]-ext),
                 world_max_tip_z_mm=np.max(world[:,2]+ext),signature=digest)
    return saved, check

if __name__=='__main__':
    stamp = datetime.now().strftime('%y%m%d_%H%M')
    base = json.loads((HERE/'fresh_261230_1114.json').read_text())
    ext = json.loads((HERE/'extended_261230_1443.json').read_text())
    previous = base['packs']+ext['packs']
    profiles = base['configs']['G140-L04']
    assert len(profiles)==12 and len(previous)==288
    assert not set(SEEDS).intersection(p['seed'] for p in previous)
    jobs = [(c,s) for s in SEEDS for c in profiles.values()]
    with ProcessPoolExecutor(max_workers=4) as pool:
        packs, checks = map(list, zip(*pool.map(pack,jobs)))
    assert len(packs)==72 and len({x['signature'] for x in packs+previous})==360
    out = HERE/f'holdout_{stamp}.json'
    with out.open('x') as f:
        json.dump(dict(packs=packs, mujoco=mj.__version__, numpy=np.__version__),f,allow_nan=False)
    with (HERE/f'packing_checks_{stamp}.csv').open('x',newline='') as f:
        wr = csv.DictWriter(f,fieldnames=checks[0])
        wr.writeheader()
        wr.writerows(checks)
    print(out, len(packs), 'unique new starts')
    for field in ('retained','fixture_max_penetration_mm','world_min_tip_z_mm','world_max_tip_z_mm'):
        v = [r[field] for r in checks]
        print(field,min(v),max(v))
