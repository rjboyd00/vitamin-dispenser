"""Create additional settled piles from the archived 12 hard capsule profiles."""
from inputs_261230_1110 import CheckedBottle, ROOT, PRIOR, np, hashlib, datetime, json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

def pack(job):
    c,seed=job
    q=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(seed)
    sig=hashlib.sha256(q.tobytes()).hexdigest()
    v=q.copy();v[:,:3]+=c['offset']
    return dict(pill=c['pill'],seed=seed,drum=c['drum'],q=v.tolist(),q_before_offset=q.tolist(),
                diameter=c['diameter'],length=c['length'],mass=c['mass'],signature=sig)

if __name__=='__main__':
    d=json.loads(next((PRIOR/'results').glob('verify_*/config*.json')).read_text())
    configs={k:{c['pill']:c for c in d['configs'] if c['name']==k} for k in ['G140-L04','G140','low-L04','low']}
    for name,conditions in configs.items():
        assert len(conditions)==12
        for c in conditions.values():
            match=next(x for x in conditions.values() if x['drum']==c['drum'])
            for k in 'left right flanks lane seat span bank grade toe_grade toe_len lip_z flat_half roof_path body_width'.split():assert c[k]==match[k]
    with ProcessPoolExecutor(max_workers=6) as pool:
        packs=list(pool.map(pack,[(c,t) for t in range(97501,97517) for c in configs['G140-L04'].values()]))
    assert len({p['signature'] for p in packs})==len(packs)==192
    print(Counter(len(p['q']) for p in packs))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with (ROOT/'input'/f'fresh_{stamp}.json').open('x') as f:json.dump(dict(packs=packs,configs=configs),f)
