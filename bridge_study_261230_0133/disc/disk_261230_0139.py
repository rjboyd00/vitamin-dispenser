"""Vertical-axis disk with one radial through-pocket and opposed fixed outlet. Units g, mm, s."""
import sys,json,csv,time,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'source'))
from fresh_261230_0138 import FRESH,plan,CheckedBottle,mj,np,vertices,orientations
from trial_261229_2305 import Trial
from contact_261229_2305 import Mechanics

def setup(p,variant):
    c=plan(p,'still','free')
    for k in ('cut','flanks','body_width','gap','flare','flat'): c.pop(k,None)
    c.update(name='disk.'+variant,cavity=variant,radius=42.,ecc=25.,disk_mass_g=50.,top=22.,
             deck_gap=.35,cover_gap=.50,exit_half=[8.5,15.6],plate=3.,
             lip=0 if variant=='straight' else 1.20)
    return c

class Disk(Mechanics):
    sliding=False
    def solid(self,x0,x1,y0,y1,z0,z1):
        assert x1>x0 and y1>y0 and z1>z0
        self.box((x0+x1)/2,(y0+y1)/2,(z0+z1)/2,(x1-x0)/2,(y1-y0)/2,(z1-z0)/2)
    def funnel(self):
        c=self.c
        # Reuse every neck and bottle surface. Replace the packer's temporary floor.
        self.loading=True
        super().funnel()
        self.g.pop()
        self.loading=False
        self.box(0,0,110,27,27,2)
        z=c['top']+c['cover_gap']
        for k in (-1,1):
            self.box(22.5*k,0,54,8.5,15.2,2)
            self.box(0,17.2*k,(52+z)/2,31,2,(52-z)/2)
            side=c['left' if k<0 else 'right']
            for (x,u),(y,v) in zip([(side[0][0],z)]+side[1:-1],side[1:]):
                self.prism([(x,u),(y,v),(k*31,v),(k*31,u)])
            h=c['lane']/2
            lo,hi=c['taper']
            self.hull([(x,k*y,v) for x in (-25,25) for y,v in [(h,22.6),(h,lo),(15.2,hi),(15.8,hi),(15.8,22.6)]])
        # Stationary roof outside the funnel footprint. A 0.5 mm running gap above the disk.
        e=c['ecc']
        lo,hi=e-45,e+45
        for a,b in ((lo,-19.2),(19.2,hi)):
            self.solid(-45,45,a,b,z,z+3)
        for a,b in ((-45,-31),(31,45)):
            self.solid(a,b,-19.2,19.2,z,z+3)
        # Stationary flat backing plate at the old pocket floor, with one aperture and tube.
        a,b=c['exit_half']
        y0,y1=2*e-b,2*e+b
        t=c['seat']
        self.solid(-45,45,lo,y0,t-c['plate'],t)
        self.solid(-45,45,y1,hi,t-c['plate'],t)
        for x0,x1 in ((-45,-a),(a,45)):
            self.solid(x0,x1,y0,y1,t-c['plate'],t)
        for x0,x1 in ((-a-3,-a),(a,a+3)):
            self.solid(x0,x1,y0,y1,-31,t-c['plate'])
        for l,u in ((y0-3,y0),(y1,y1+3)):
            self.solid(-a-3,a+3,l,u,-31,t-c['plate'])
        self.box(0,2*e,-54,70,70,2)
    def drive(self):
        c=self.c
        e,R=c['ecc'],c['radius']
        lo=-e-c['span']/2
        hi=-e+c['span']/2
        b,t=c['seat']+c['deck_gap'],c['top']
        m=c['disk_mass_g']
        iz=.5*m*R*R
        ix=m*(3*R*R+(t-b)**2)/12
        self.g.append(f'<body name="wheel" pos="0 {e} 0"><joint type="hinge" axis="0 0 1"/><inertial pos="0 0 {(t+b)/2}" mass="{m}" diaginertia="{ix} {ix} {iz}"/>')
        # Four full-depth convex solids tile a polygonal disk around the through-slot.
        # All shared chords use exactly the same circle endpoints.
        def edge(y):
            return math.sqrt(R*R-y*y)
        theta0,theta1=math.asin(lo/R),math.asin(hi/R)
        for p,q,n in ((math.pi-theta0,2*math.pi+theta0,24),(theta1,math.pi-theta1,66)):
            self.hull([(R*math.cos(a),R*math.sin(a),z) for a in np.linspace(p,q,n) for z in (b,t)])
        for k in (-1,1):
            outer=[(k*R*math.cos(a),R*math.sin(a),z) for a in np.linspace(theta0,theta1,22) for z in (b,t)]
            inner=[(k*x,y,z) for x,z in [(c['r'],b),(c['r'],c['flare_z']),(c['r']+c['lip'],t)] for y in (lo,hi)]
            assert edge(lo)>c['r']+c['lip']
            self.hull(outer+inner)
        self.g.append('</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="4" diaginertia="900 900 900"/></body>')
        self.g.append('<body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body>')

class DiskTrial(Trial):
    geometry=Disk
    def __init__(self,c,initial,seed):
        super().__init__(c,initial,seed)
        assert self.m.body('wheel').id==1 and self.m.body('p0').id==4
        self.full=0
        self.outlet={}
        self.errors=set()
        self.corners=vertices(c)
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.steps%round(.001/self.dt)==0:
            if self.d.ncon:self.full+=int(self.d.solver_niter.max()>=self.m.opt.iterations)
            x,y,z=self.s.q[:,:3].T
            e=self.cfg['ecc']
            a,b=self.cfg['exit_half']
            # Check the feed, swept region, outlet tunnel, and receiver independently.
            outside=((z>22.5)&((abs(x)>31)|(abs(y)>21)))|((z>=self.cfg['seat'])&(z<=22.5)&(np.hypot(x,y-e)>42.1))
            bad=(z<self.cfg['seat']-1)&(z>=-29)&((abs(x)>a)|(abs(y-2*e)>b))
            self.errors.update(np.flatnonzero(bad|outside).tolist())
            for i in np.flatnonzero((z<-29)&(z>-36)):
                if i in self.outlet:continue
                if abs(x[i])<=a and abs(y[i]-2*e)<=b and z[i]>=-31:
                    self.outlet[int(i)]=[round(float(j),5) for j in (self.d.time,x[i],y[i],z[i])]
                else:self.errors.add(int(i))
        return tq
    def extra(self):
        return dict(pinch_source=self.mon.source)
    def radial(self):
        c=self.cfg
        ids=[i for i in range(self.s.count) if i not in self.departed]
        q=self.s.q[ids]
        xyz=self.corners@orientations(q).transpose(0,2,1)+q[:,None,:3]
        m=np.minimum.reduce([22.5-xyz[:,:,2].max(1),c['span']/2-abs(xyz[:,:,1]).max(1),
               xyz[:,:,2].min(1)-c['seat'],(c['r']+np.clip((xyz[:,:,2]-c['flare_z'])/(22-c['flare_z']),0,1)*c['lip']-abs(xyz[:,:,0])).min(1)])
        i=m.argmax()
        return dict(seated=int(m[i]>=-.05),candidate=ids[i],margin_mm=round(float(m[i]),4),
                    wait_above=int(q[:,2].min()>37),center_z=round(float(q[i,2]),4))
    def run(self,n):
        rs=super().run(n)
        assert not self.errors and self.departed==self.outlet.keys(),(self.seed,self.errors,self.departed,self.outlet)
        for r in rs:
            r.update(chute_txyz=json.dumps({str(i):self.outlet[int(i)] for i in r['exits'].split()}),
                     batch_limit_samples=self.full,warnings='')
        return rs

def run_job(job):
    cs,seed,n=job
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        init=CheckedBottle(dict(cs[0],step=.00025,mu=.3)).pack(seed)
        assert not warnings
        out=[]
        for c in cs:
            trial=DiskTrial(c,init,seed)
            rows=trial.run(n)
            assert not warnings and not trial.full,(c['pill'],seed,c['name'],warnings,trial.full)
            out.extend(rows)
        return out
    finally:mj.set_mju_user_warning(old)

def batch(seeds,n,variants,workers):
    tag=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/f'run_{tag}'
    folder.mkdir()
    print(folder,flush=True)
    cases=[[setup(p,k) for k in variants] for p in FRESH]
    jobs=[(cs,s,n) for s in seeds for cs in cases]
    spec=dict(configs=sum(cases,[]),seeds=list(seeds),turns=n,pack_step=.00025,pack_mu=.3,engine=mj.__version__,numpy=np.__version__,python=sys.version.split()[0])
    (folder/f'config_{tag}.json').write_text(json.dumps(spec,indent=2))
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool,(folder/f'cycles_{tag}.csv').open('x') as f:
        writer=None
        for j,seq in enumerate(pool.map(run_job,jobs)):
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=list(seq[0]))
                writer.writeheader()
            writer.writerows(seq)
            f.flush()
            print(j+1,len(jobs),seq[0]['pill'],seq[0]['seed'],[(r['design'],r['status'],r['drops'],r['pinch_ms']) for r in seq],round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':
    batch(range(7101,7109),2,['straight','flare'],5)
