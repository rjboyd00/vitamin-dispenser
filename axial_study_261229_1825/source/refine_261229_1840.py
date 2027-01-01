"""Three step sizes, changed either from release or only at the loading pause."""
from sweep_261229_1833 import SweepRun,ROOT,BASE,load,mj,np,datetime,json,csv,time,ProcessPoolExecutor
from comparison_261229_1835 import designs
import hashlib
class Refine(SweepRun):
    def at_inlet(self):
        # Held geometry, drive timing, poses, velocities, and warm start before change.
        h=hashlib.sha256()
        for a in [self.d.qpos,self.d.qvel,self.d.qacc_warmstart,
                  np.array([self.d.time,self.t0,self.envelope])]:h.update(a.tobytes())
        self.e['state']=0.
        self.state_hash=h.hexdigest()
        step=self.cfg['after_step']
        scale=round(self.dt/step)
        assert abs(self.dt-step*scale)<1e-10
        self.steps*=scale
        self.dt=step
        for s in (self.fixed,self.moving):
            if s:s.m.opt.timestep=step
        return super().at_inlet()
def options():
    return [dict(c,step=start,after_step=end,name=tag+'__'+c['name'])
            for tag,start,end in [('base',.0005,.0005),('half',.00025,.00025),('quarter',.000125,.000125),
             ('holdhalf',.0005,.00025),('holdquarter',.0005,.000125)]
            for c in (designs()[0],designs()[3])]
def trial(seed):
    init=load(BASE,seed)
    states={}
    rows=[]
    for cfg in options():
        s=Refine(cfg,seed,init)
        r,=s.run(1)
        assert s.state_hash==states.setdefault(cfg['step'],s.state_hash)
        r['state']=s.state_hash
        rows.append(r)
    return rows
if __name__=='__main__':
    seeds=list(range(801,821))
    path=ROOT/'results'/datetime.now().strftime('refine_%y%m%d_%H%M')
    path.mkdir()
    doc=dict(configs=options(),seeds=seeds,cycles=1,engine=mj.__version__,numpy=np.__version__)
    (path/f'config_{path.name[-11:]}.json').write_text(json.dumps(doc,indent=2))
    print(path,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=[r for records in pool.map(trial,seeds) for r in records]
    with (path/f'cycles_{path.name[-11:]}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    print(len(rows),'attempts',round(time.time()-start,1),'s',flush=True)
