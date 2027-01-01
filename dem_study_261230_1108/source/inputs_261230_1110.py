"""Export compiled collision solids and paired starts for an independent solver."""
import csv, hashlib, json, sys
from collections import Counter
from datetime import datetime
from pathlib import Path
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT.parent / 'handoff_study_261230_0157'
sys.path.insert(0, str(PRIOR/'source'))
sys.dont_write_bytecode = True
from sensitivity_261230_0207 import FRESH, Transfer, CheckedBottle
from score_261230_0208 import load, clean, ok
NAMES = ['G140-L04','G140','low','low-L04']
STAGES = [('verify','',250),('sensitivity','.fine',125),('refine','.quarter',62.5)]
SEEDS = [8601,8602]

def rot(q):
    mat=np.empty(9)
    mj.mju_quat2Mat(mat,q)
    return mat.reshape(3,3)

def prism(ring,h):
    n=len(ring)
    points=[[x,y,z] for z in [-h,h] for x,y in ring]
    faces=[]
    for i in range(1,n-1):
        faces.extend([[0,i+1,i],[n,n+i,n+i+1]])
    for i in range(n):
        j=(i+1)%n
        faces.extend([[i,j,j+n],[i,j+n,i+n]])
    return np.asarray(points),np.asarray(faces)

def parts(c):
    # Must follow the original Slide.funnel and Wheel.drive constructors.
    static=['neck','bottle_shoulder','bottle_wall']*16
    static+=['neck_land']*2+['lid','shoulder_seal','shoulder_seal','roof','rear_wall',
                           'throat_end','end_plate_front','end_plate_back','lip_bridge']
    static+=['approach','approach_bank_left','approach_bank_right']
    if c['toe_len']: static+=['exit','exit_bank_left','exit_bank_right']
    static+=['cover']*(3 if c['toe_len'] else 2)
    rotor=['cradle']
    for side in ('left','right'):
        static += [f'{s}_{side}' for s in ['rail','throat','throat_flare','throat_land']+
                   ['bore']*21+['outlet']]
        rotor += [f'{s}_{side}' for s in ['chamfer','slot_wall','flare','end_disc']]
    return static+['catch_floor'],rotor

class Solids:
    def __init__(self, trial):
        self.m,self.d=trial.m,trial.d
        self.error=0.
        self.plane_error=0.
    def get(self,i,role):
        m,d=self.m,self.d
        center=m.geom_pos[i]
        R=rot(m.geom_quat[i])
        t=m.geom_type[i]
        a,b,h=m.geom_size[i].tolist()
        data=dict(id=i,role=role,center=center.tolist())
        if t==mj.mjtGeom.mjGEOM_BOX:
            x,tri=prism([[-a,-b],[a,-b],[a,b],[-a,b]],h)
            data.update(type='box',half_size=[a,b,h],rotation=R.tolist())
        elif t==mj.mjtGeom.mjGEOM_CYLINDER:
            u=2*np.pi*np.arange(128)/128
            x,tri=prism(a*np.c_[np.cos(u),np.sin(u)],b)
            data.update(type='cylinder',radius=a,half_length=b,axis=R[:,2].tolist())
        else:
            assert t==mj.mjtGeom.mjGEOM_MESH
            k=m.geom_dataid[i]
            v,f=m.mesh_vertadr[k],m.mesh_faceadr[k]
            x=m.mesh_vert[v:v+m.mesh_vertnum[k]].astype(float)
            tri=m.mesh_face[f:f+m.mesh_facenum[k]].astype(int)
            data.update(type='mesh')
        pts=x@R.T+center
        body=m.geom_bodyid[i]
        world=x@d.geom_xmat[i].reshape(3,3).T+d.geom_xpos[i]
        delta=np.max(np.abs(pts@d.xmat[body].reshape(3,3).T+d.xpos[body]-world))
        self.error=max(self.error,float(delta))
        # Export closed triangulated boundaries, omitting interior and duplicate points.
        used,inds=np.unique(tri.ravel(),return_inverse=True)
        pts=pts[used]
        tri=inds.reshape(-1,3)
        u,v,w=pts[tri].transpose(1,0,2)
        n=np.cross(v-u,w-u)
        assert np.min(np.linalg.norm(n,axis=1))>1e-10
        n/=np.linalg.norm(n,axis=1,keepdims=True)
        assert np.min(np.sum(n*(u-pts.mean(0)),axis=1))>0
        self.plane_error=max(self.plane_error,float((n@pts.T-(n*u).sum(axis=1)[:,None]).max()))
        edges=Counter((a,b) for face in tri.tolist() for a,b in zip(face,face[1:]+face[:1]))
        assert all(t==edges[b,a]==1 for (a,b),t in edges.items())
        return dict(data,vertices=pts.tolist(),faces=tri.tolist())
    def setup(self,c):
        sta,rotor=parts(c)
        assert list(self.m.geom_bodyid[:len(sta)+len(rotor)+1])==[0]*len(sta)+[1]*len(rotor)+[4]
        geom=dict(static=[self.get(i,r) for i,r in enumerate(sta)],
                  rotor=[self.get(i,r) for i,r in enumerate(rotor,len(sta))],
                  initial_deg=c['initial'],axis=[0,1,0],origin=[0,0,0],
                  inertia=self.m.body_inertia[1].tolist(),mass=float(self.m.body_mass[1]))
        return geom

def export():
    configs={k:{} for k in NAMES}
    stages={}
    rows=[]
    for batch,suffix,us in STAGES:
        path,=(PRIOR/'results').glob(batch+'_*/config*.json')
        archived=json.loads(path.read_text())
        assert archived['engine']==mj.__version__ and archived['numpy']==np.__version__
        stages[batch]={c['name'].removesuffix(suffix) if not suffix or c['name'].endswith(suffix) else '':{} for c in archived['configs']}
        for c in archived['configs']:
            k=c['name'].removesuffix(suffix)
            if k not in NAMES or c['pill'] not in FRESH or c['name']!=k+suffix: continue
            assert np.isclose(c['step']*1e6,us)
            stages[batch][k][c['pill']]=c
            if not suffix: configs[k][c['pill']]=c
            else:
                assert all(c[x]==z for x,z in configs[k][c['pill']].items() if x not in ('step','name'))
        for r in load(batch):
            k=r['design'].removesuffix(suffix)
            if k not in NAMES or r['design']!=k+suffix or r['pill'] not in FRESH or r['seed'] not in SEEDS or r['turn']>2: continue
            assert r['turn_step']*1e6==us and not r['warnings'] and not r['batch_limit_samples']
            rows.append(dict(r,design=k,step_us=us,clean=bool(clean(r)),ordered=bool(ok(r)),source=batch))
        stages[batch]={k:stages[batch][k] for k in NAMES}
    assert len({(r['step_us'],r['design'],r['pill'],r['seed']) for r in rows})==144
    packs=[]; geometries={k:{} for k in NAMES}; capsules={}; checks=[]
    for p in FRESH:
        c=configs[NAMES[0]][p]
        for seed in SEEDS:
            q=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(seed)
            sig=hashlib.sha256(q.tobytes()).hexdigest()
            matches=[r for r in rows if r['pill']==p and r['seed']==seed]
            assert {r['start_signature'] for r in matches}=={sig}
            assert {r['pieces'] for r in matches}=={len(q)}
            wt=Transfer(c,q,seed)
            world=wt.s.q.copy()
            assert np.array_equal(world[:,:3],q[:,:3]+c['offset']) and np.array_equal(world[:,3:],q[:,3:])
            assert not wt.d.qvel.any()
            packs.append(dict(pill=p,seed=seed,drum=c['drum'],q=world.tolist(),q_before_offset=q.tolist(),
                diameter=c['diameter'], length=c['length'],mass=c['mass'],signature=sig,
                inertia=wt.m.body_inertia[-1].tolist(),inertial_quat=wt.m.body_iquat[-1].tolist()))
            if p not in capsules:
                capsules[p]=Solids(wt).get(wt.s.pill_geom,'capsule')
            for k in NAMES:
                if c['drum'] in geometries[k]:continue
                conf=configs[k][p]
                test=Solids(Transfer(conf,q,seed))
                g=test.setup(conf)
                assert test.error<1e-9 and test.plane_error<1e-4,(test.error,test.plane_error)
                geometries[k][c['drum']]=g
                checks.append(dict(design=k,drum=c['drum'],static=len(g['static']),rotor=len(g['rotor']),
                                   transform_error_mm=test.error,convex_error_mm=test.plane_error))
    assert len(checks)==8 and len(packs)==12
    print(len(rows),'turns,',len(packs),'packs,',len(checks),'geometries')
    return dict(units='mm g s; q = x y z qw qx qy qz; local capsule +Z; q includes offset',
                packs=packs,geometries=geometries,configs=configs,stage_configs=stages,capsules=capsules,
                baselines=rows,checks=checks)

if __name__=='__main__':
    data=export()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    file=ROOT/'input'/f'benchmark_{stamp}.json'
    payload=json.dumps(data,separators=(',',':'),allow_nan=False)
    assert json.loads(payload)==data
    with file.open('x') as stream: stream.write(payload)
    print(file,len(payload))
