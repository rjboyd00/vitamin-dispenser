"""Co-register native launches in the floor and drum worlds without modifying either driver."""
import csv,hashlib,json,sys
from pathlib import Path
import numpy as np
import mujoco as mj
HERE=Path(__file__).resolve().parent
CAP=HERE.parent
sys.path[:0]=[str(CAP/p)for p in ('double_stop_270101_1503','gentle_270101_1444',
    'roll_feed_270101_1328','landing_270101_1307','clutch_270101_1243','../flow','../source')]
import loading_270101_1512 as d
sys.path[:0]=[str(CAP/p)for p in (
    'recovery_270101_1201','tipping_270101_1132','restore_270101_1132/guide_270101_0147',
    'restore_270101_1132/junction_270101_0121','lead_270101_0052','guide_270101_0024',
    'comb_261231_2350','crank_261231_2320','follower_261231_2247','start_261231_2229',
    'orient_261231_2202','loads_261231_2125','actuation_261231_2058','../discharge_261231_1933','.')]
import watch_270101_1202 as w
get=w.play.__globals__
def floor_rig(i=12541,l='last2',s=611,us=62.5):
 q=get['relabel'](get['getrig'](w.baseline,get['AXES'][0],i,l,s,us))
 q.errors=1;q.pair=1;q.frames=[]
 get['reset_layout'](q,w.baseline,True,0.)
 return q
def drum_rig(i=12541,l='last2',r=0,us=62.5,o=d.immediate):
    setting=d.replace(d.guarded,name=o.name,mode=o.parked,after=26 if o.return_deg else 14)
    return d.make_trial((i,l,r,us,1),setting,{i:d.shaped(d.Narrow,o)},438000000,d.partial(d.Motion,face=d.ref,profile=o))

def digest(x):
    return hashlib.sha256(x.tobytes()).hexdigest()[:16]
loads=['solo','last2','pile']
def initial(m,pose,prefix):
    # Check signed collision distances between every piece and all other solids, once per pair.
    n=len(pose)
    data=mj.MjData(m)
    data.qpos[:-7*n]=prefix
    data.qpos[-7*n:]=pose.ravel()
    mj.mj_forward(m,data)
    assert data.ncon==0 and not data.qvel[-6*n:].any()
    np.testing.assert_allclose(data.xpos[-n:],pose[:,:3],atol=1e-12,rtol=0.)
    np.testing.assert_allclose(data.xquat[-n:],pose[:,3:],atol=1e-12,rtol=0.)
    start=m.ngeom-n
    distances=[(mj.mj_geomDistance(m,data,i,j,20.,None),i,j) for i in range(start,m.ngeom) for j in range(i)]
    gap=min(a for a,i,j in distances if j<start)
    pair=min((a for a,i,j in distances if j>=start),default=20.)
    assert min(gap,pair)>0,(gap,pair)
    return gap,pair

def mesh(m,j):
    k=int(m.geom_dataid[j]);assert k>=0
    pos=m.mesh_vertadr[k]
    return m.mesh_vert[pos:pos+m.mesh_vertnum[k]]
class Pair:
    def __init__(self,i,load,rep,us=62.5,profile=d.immediate):
        self.i,self.load,self.rep,self.us=i,load,rep,us
        self.job=(i,load,rep,us)
        f=self.f=floor_rig(*self.job)
        z=self.z=drum_rig(i,load,rep-611,us,profile)
        n=f.n
        assert n==z.s.n=={'solo':1,'last2':2,'pile':5}[load]
        self.old=digest(z.start)
        # Only the free bodies and their pose digest change. Preserve generated controller noise verbatim.
        z.start=f.q.copy()
        z.meta['pose']=digest(z.start)
        a=f.model;b=z.s.model
        assert a.opt.timestep==b.opt.timestep and np.array_equal(a.opt.gravity,b.opt.gravity)
        for attr in ['body_mass','body_inertia','body_ipos','body_iquat','geom_size','geom_pos',
                     'geom_quat','geom_type','geom_friction','geom_solref','geom_solimp','geom_condim']:
            assert np.array_equal(getattr(a,attr)[-n:],getattr(b,attr)[-n:]),attr
        for k in range(1,n+1):
            assert np.array_equal(mesh(a,-k),mesh(b,-k))
            assert np.array_equal(f.feed.vs[-k],z.s.vs[-k])
        for attr in ['geom_type','geom_pos','geom_size','geom_quat']:
            assert np.array_equal(getattr(a,attr)[:17],getattr(b,attr)[:17]),attr
        f.reset()
        self.fp=f.data.qpos[:-7*n].copy()
        self.dp=b.qpos0[:-7*n].copy()
        self.dp[:4]=[0.,1.25*np.cos(np.deg2rad(115)),0.,-1.25*np.cos(np.deg2rad(115))]
        self.dp[4]=0. if profile.parked else -np.deg2rad(65)
        fg,fp=initial(a,f.q,self.fp)
        dg,dp=initial(b,z.start,self.dp)
        dims=np.ptp(f.feed.vs[0],axis=0)
        self.base=dict(case=i,shape=d.lib.cases[i]['shape'],load=load,rep=rep,us=us,
            pose=digest(f.q),native_drum_pose=self.old,profile=profile.name,
            mass_g=a.body_mass[-1],length_mm=dims[2],width_mm=dims[0],thickness_mm=dims[1],
            floor_gap_mm=fg,drum_gap_mm=dg,pair_gap_mm=min(fp,dp)if n>1 else '',
            floor_L=f.pocket.L,floor_W=f.pocket.W,floor_H=f.pocket.H,drum_L=z.s.pocket[0],
            drum_W=2*z.s.pocket[1],drum_Z=z.s.pocket[2],floor_well_clearance=f.margin,
            inertia_g_mm2=json.dumps(a.body_inertia[-1].tolist()),launch=json.dumps(f.q.tolist()))
    def run(self):
        rows,traces,other=w.trial(w.baseline,self.job)
        q=self.f;z=self.z
        assert np.array_equal(other.q,q.q)
        first=rows[0]
        # Floor trace fields 9:16 are world-frame position and quaternion at first integration.
        actual_floor=traces[0][0,:,9:16]
        mr=z.trial()
        init=z.arrays[0][0]
        np.testing.assert_allclose(init[:-7*q.n],self.dp,rtol=0.,atol=1e-12)
        actual_drum=init[-7*q.n:].reshape(-1,7)
        np.testing.assert_allclose(actual_floor,actual_drum,atol=1e-12,rtol=0.)
        assert np.array_equal(actual_drum,q.q)
        h,c,s=other.frames[0]
        return dict(**self.base,max_launch_delta=float(np.abs(actual_floor-actual_drum).max()),
            native_floor_seed=first['unit'],drum_seed=z.meta['seed'],
            floor_sensor=hashlib.sha256(c.tobytes()+s.tobytes()).hexdigest()[:20],
            drum_sensor=digest(z.errors),floor_attempts=len(rows),floor_code=first['code'],
            drum_code=mr['solver_code'],floor_exits=first['exits_n'],drum_exits=mr['lower'],
            floor_guide=first['guide_stall'],floor_release=first['released'],drum_turn=mr['turn'],
            floor_warning=first['numerical'],drum_overlap=mr['overlap_flag'],floor_trigger=first['trigger_s'],
            drum_seen=mr['seen'],drum_stall=mr['stall'],floor_blade_N=first['blade_N'],
            drum_jaw_N=mr['jaw_peak_N'],floor_max_mm=first['max_mm'],drum_max_mm=mr['max_overlap_mm'])
def process(job):
    mode,i,l,rep=job
    test=Pair(i,l,rep)
    return test.base if mode=='preflight' else test.run()
def main(mode):
    from concurrent.futures import ThreadPoolExecutor
    choices={'preflight':(d.group17,[611]),'pilot':([12541],[611,612,613]),'shapes':([301,10429,2566,552],[611])}
    ids,reps=choices[mode]
    jobs=[(mode,i,l,s)for i in ids for l in loads for s in reps]
    with ThreadPoolExecutor(2 if mode=='preflight'else 1) as pool, (HERE/(mode+'_270101_1603.csv')).open('x')as out:
        for j,r in enumerate(pool.map(process,jobs)):
            if j==0:
                writer=csv.DictWriter(out,fieldnames=list(r))
                writer.writeheader()
            writer.writerow(r);out.flush()
            if j%20==0:print(mode,j+1,len(jobs),flush=True)
    print('complete',mode,len(jobs))
if __name__=='__main__':main(sys.argv[1])
