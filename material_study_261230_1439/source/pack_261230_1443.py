"""New independent piles of twelve profiles for the extended run. Reference packing only."""
from pathlib import Path
from datetime import datetime
import json,sys,hashlib
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'source/reference_261230_1113/source'))
from batch_261229_2305 import CheckedBottle
import mujoco as mj, numpy as np

def settle(job):
    c,seed=job
    q=CheckedBottle(dict(c,step=.00025,mu=.30)).pack(seed)
    v=q.copy();v[:,:3]+=c['offset']
    return dict(seed=seed,pill=c['pill'],drum=c['drum'],q=v.tolist(),q_before_offset=q.tolist(),
        signature=hashlib.sha256(q.tobytes()).hexdigest(),diameter=c['diameter'],length=c['length'],mass=c['mass'])
if __name__=='__main__':
    base=json.loads((ROOT/'input/fresh_261230_1114.json').read_text())
    configs=base['configs']['G140-L04']
    assert len(configs)==12
    jobs=[(c,seed) for seed in range(120601,120609) for c in configs.values()]
    with ProcessPoolExecutor(max_workers=4) as pool:
        out=list(pool.map(settle,jobs))
    assert len({x['signature'] for x in out+base['packs']})==288
    print(len(out),'piles, min-max',min(len(x['q']) for x in out),max(len(x['q']) for x in out))
    dest=ROOT/'input'/datetime.now().strftime('extended_%y%m%d_%H%M.json')
    with dest.open('x') as f:json.dump(dict(packs=out,mujoco=mj.__version__,numpy=np.__version__),f)
