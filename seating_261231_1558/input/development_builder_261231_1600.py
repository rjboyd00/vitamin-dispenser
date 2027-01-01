"""Build the 48 independent development starts using the same fixture as the holdout."""
from holdback_builder_261231_1559 import (
    HERE, PAST, one, centers, Counter, ProcessPoolExecutor, datetime,
    csv, hashlib, json, time, mj, np
)

SEEDS = range(155941, 155989)
ORDER_SEED = 917141

def develop(job):
    p, r = one(job)
    r['split'] = 'development'
    return p, r

def main():
    tag = datetime.now().strftime('%y%m%d_%H%M')
    old = [p for f in PAST for p in json.loads((HERE/f'{f}.json').read_text())['packs']]
    assert len(old)==780 and set(SEEDS).isdisjoint(p['seed'] for p in old)
    configs = json.loads((HERE/'fresh_261230_1114.json').read_text())['configs']['G140-L04']
    profiles = {k:c for k,c in configs.items() if c['drum']=='H24'}
    assert len(profiles)==6
    # Replay one saved start to check the self-contained fixture against the original.
    prior = next(p for p in old if p['seed']==155621 and p['pill']=='BI1')
    assert one((profiles['BI1'],155621))[0] == prior, 'original calibration start differs'
    print('Original fixture matched the saved BI1 start at seed 155621.',flush=True)
    # Each consecutive group of six IDs gives one independent seed to each profile.
    rng = np.random.default_rng(ORDER_SEED)
    order = [str(key) for _ in range(8) for key in rng.permutation(list(profiles))]
    jobs = [(profiles[k],s) for k,s in zip(order,SEEDS,strict=True)]
    packs,checks = [],[]
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=1) as pool:
        for p, r in pool.map(develop,jobs):
            packs.append(p)
            checks.append(r)
            if len(packs)%24==0:
                print(len(packs),'of 48 in',round(time.monotonic()-start,1),'s',flush=True)
    assert len(packs)==len({p['seed'] for p in packs})==48
    assert Counter(p['pill'] for p in packs)=={k:8 for k in profiles}
    assert len({p['signature'] for p in packs+old})==len(packs+old)
    assert len(centers(packs))==sum(len(p['q']) for p in packs)
    assert centers(packs).isdisjoint(centers(old))
    for p in packs:
        q = np.array(p['q_before_offset'])
        assert hashlib.sha256(q.tobytes()).hexdigest()==p['signature']
        cfg = profiles[p['pill']]
        q[:,:3] += cfg['offset']
        assert np.array_equal(q,np.array(p['q']))
        assert all(cfg[k]==p[k] for k in ('diameter','length','mass','drum'))
    print('Centers prior and new',len(centers(old)),len(centers(packs)))
    print('All fills below 16',[(p['seed'],p['pill'],len(p['q'])) for p in packs if len(p['q'])!=16])
    for k in ('retained','fixture_max_penetration_mm','world_min_tip_z_mm','world_max_tip_z_mm','mujoco_warnings'):
        print(k,min(r[k] for r in checks),max(r[k] for r in checks))
    path=HERE/f'development_{tag}.json'
    with (HERE/f'development_checks_{tag}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0])
        w.writeheader()
        w.writerows(checks)
    with path.open('x') as f:
        json.dump(dict(packs=packs, development_seeds=list(SEEDS), order_seed=ORDER_SEED,
                       mujoco=mj.__version__, numpy=np.__version__),f,allow_nan=False)
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
