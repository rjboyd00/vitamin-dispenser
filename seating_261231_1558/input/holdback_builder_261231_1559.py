"""Recreate 240 independent MuJoCo bottle starts. No dispenser run or outcome selection.

This is a standalone copy of the original packing fixture, limited to H24 capsules.
Uses this directory's archived configurations and prior layouts. The companion
contact check runs separately in the simulation environment.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from math import sqrt, sin, cos, pi
from pathlib import Path
import csv, hashlib, json, math, time
import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
SEEDS = range(155701, 155941)
ORDER_SEED = 917140
PAST = ['benchmark_261230_1110', 'fresh_261230_1114', 'extended_261230_1443',
        'holdout_261230_1530', 'validation_261231_0017', 'rail_fills_261231_0101',
        'reserve_261231_1226', 'fresh_pulses_261231_1430', 'matched_piles_261231_1445']


def vertices(c):
    """Original 20 × 13 capsule construction from profiles_261229_2304."""
    assert c['shape']=='capsule'
    L,W,H=c['length'],c['diameter'],c['thickness']
    a=np.arange(20)*math.pi/10
    out=[]
    for t in np.linspace(-np.pi/2,np.pi/2,13):
        ends=(-1,1) if abs(t)<1e-6 else [np.sign(t)]
        for side in ends:
            for u in a:
                out.append([W/2*np.cos(u)*np.cos(t),H/2*np.sin(u)*np.cos(t),side*(L-W)/2+W/2*np.sin(t)])
    v=np.unique(np.round(out,9),axis=0)
    assert np.allclose(np.ptp(v,axis=0),[W,H,L])
    return v


def vec(x):
    return ' '.join(f'{v:.8g}' for v in x)

class Mechanics:
    """Gravity packing subset of contact_261229_2305 in millimetres, grams, and seconds."""
    def __init__(self, cfg, count):
        self.c=cfg
        self.g=[]
        self.assets=[]
        self.funnel()
        s=cfg['step']
        points=vec(vertices(cfg).ravel())
        self.assets.append(f'<mesh name="tablet" vertex="{points}"/>')
        for i in range(count):
            form='type="mesh" mesh="tablet"'
            self.g.append(f'<body name="p{i}" pos="0 0 {120+30*i}"><freejoint/><geom name="p{i}" {form} mass="{cfg["mass"]}" contype="1" conaffinity="3"/></body>')
        self.xml=f"""<mujoco><compiler angle="radian" inertiafromgeom="auto"/>
        <option timestep="{s}" gravity="0 0 -9810" integrator="implicitfast" solver="Newton" cone="elliptic" iterations="12" tolerance="1e-7" impratio="3" jacobian="sparse" ccd_tolerance="0.00001"/>
        <default><geom contype="2" conaffinity="1" condim="3" friction="{cfg['mu']} 0 0" solref="0.0015 1" solimp=".93 .98 .1"/></default>
        <asset>{''.join(self.assets)}</asset><worldbody>{''.join(self.g)}</worldbody></mujoco>"""
        self.m=mj.MjModel.from_xml_string(self.xml)
        self.m.opt.iterations=cfg['iterations']
        self.m.opt.ccd_iterations=cfg['ccd']
        self.d=mj.MjData(self.m)
        self.q=self.d.qpos[-7*count:].reshape(-1,7)
        self.pill_geom=self.m.ngeom-count
        self.count=count
    def box(self,x,y,z,dx,dy,dz,rotation=0,tilt=0):
        self.g.append(f'<geom type="box" pos="{vec([x,y,z])}" size="{vec([dx,dy,dz])}" euler="{rotation} {tilt} 0"/>')
    def hull(self,verts):
        name=f'h{len(self.assets)}'
        self.assets.append(f'<mesh name="{name}" vertex="{vec(np.asarray(verts).ravel())}"/>')
        self.g.append(f'<geom type="mesh" mesh="{name}"/>')
    def funnel(self):
        # Tangent regular polygons approximate circular bottle, throat, and drum bore.
        c=self.c
        n=16
        for i in range(n):
            th=2*pi*i/n
            for r0,z0,r1,z1 in [(14,52,14,74),(14,74,20,80),(20,80,20,2600)]:
                if r0==r1:
                    self.g.append(f'<geom type="box" pos="{vec([(r0+1)*cos(th),(r0+1)*sin(th),(z0+z1)*.5])}" size="1 {r0*np.tan(pi/n)+.1} {(z1-z0)*.5}" euler="0 0 {th}"/>')
                else:
                    self.hull([((r+j)*cos(th)-t*sin(th),(r+j)*sin(th)+t*cos(th),z)
                                for r,z in [(r0,z0),(r1,z1)] for j in (0,2) for t in [-4.1,4.1]])
        for k in (-1,1):
            self.box(0, k*14.9,54,20,3,2)
        self.box(0,0,50,26,26,2)

class Bottle(Mechanics):
    def __init__(self,c):
        super().__init__(c,c['fill'])
    def pack(self,seed):
        rng=np.random.default_rng(seed)
        d=2*np.linalg.norm(vertices(self.c),axis=1).max()
        self.q[:,2]=80+d*.6+np.arange(self.count)*(d+.5)
        self.q[:,:2]=rng.uniform(-1,1,(self.count,2))*(19.8-d*.52)/sqrt(2)
        q=rng.normal(size=(self.count,4))
        self.q[:,3:]=q/np.linalg.norm(q,axis=1)[:,None]
        mj.mj_forward(self.m,self.d)
        assert self.d.ncon==0
        duration=max(.76,.38+sqrt(2*(self.count*d)/9810))
        mj.mj_step(self.m,self.d,nstep=round(duration/self.c['step']))
        mj.mj_forward(self.m,self.d)
        zaxes=self.d.xmat[-self.count:].reshape(-1,3,3)[:,2,:]
        top=self.q[:,2]+(zaxes@vertices(self.c).T).max(axis=1)
        keep=top<107.9
        assert not self.d.warning.number.any() and keep.sum()>=5
        return self.q[keep].copy()


def one(job):
    profile, seed = job
    warnings = []
    handler = mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        bottle = Bottle(dict(profile, step=.00025, mu=.30))
        q = bottle.pack(seed)
    finally:
        mj.set_mju_user_warning(handler)
    if warnings:
        raise RuntimeError((seed, profile['pill'], warnings))
    assert np.isfinite(q).all() and np.max(abs(np.linalg.norm(q[:,3:],axis=1)-1)) < 1e-10
    world = q.copy()
    world[:,:3] += profile['offset']
    digest = hashlib.sha256(q.tobytes()).hexdigest()
    saved = dict(seed=seed, pill=profile['pill'], drum=profile['drum'], q=world.tolist(),
                 q_before_offset=q.tolist(), signature=digest, diameter=profile['diameter'],
                 length=profile['length'], mass=profile['mass'])
    w,x,y,z = q[:,3:].T
    radius = profile['diameter']/2
    half = profile['length']/2 - radius
    ext = radius + half*abs(1-2*(x*x+y*y))
    check = dict(seed=seed, pill=profile['pill'], drum=profile['drum'], retained=len(q),
                 fixture_max_penetration_mm=max(0.,-min(bottle.d.contact.dist,default=0.)),
                 world_min_tip_z_mm=np.min(world[:,2]-ext),
                 world_max_tip_z_mm=np.max(world[:,2]+ext), signature=digest,
                 mujoco_warnings=len(warnings), split='validation')
    return saved, check


def centers(packs):
    return {tuple(np.round(q[:3],7)) for p in packs for q in p['q']}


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
    order = [str(key) for _ in range(40) for key in rng.permutation(list(profiles))]
    jobs = [(profiles[k],s) for k,s in zip(order,SEEDS,strict=True)]
    packs,checks = [],[]
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=2) as pool:
        for p, r in pool.map(one,jobs):
            packs.append(p)
            checks.append(r)
            if len(packs)%24==0:
                print(len(packs),'of 240 in',round(time.monotonic()-start,1),'s',flush=True)
    assert len(packs)==len({p['seed'] for p in packs})==240
    assert Counter(p['pill'] for p in packs)=={k:40 for k in profiles}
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
    path=HERE/f'holdback_{tag}.json'
    with (HERE/f'holdback_checks_{tag}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0])
        w.writeheader()
        w.writerows(checks)
    with path.open('x') as f:
        json.dump(dict(packs=packs, validation_seeds=list(SEEDS), order_seed=ORDER_SEED,
                       mujoco=mj.__version__, numpy=np.__version__),f,allow_nan=False)
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
