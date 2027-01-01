"""Collision-audited runs. Hold initial gravity packs fixed across all comparisons."""
from trial_261229_2305 import *
from collections import Counter

class CheckedBottle(Bottle):
    def __init__(self,c):
        super().__init__(c)
        self.m.opt.ccd_iterations=c['ccd']
class CheckedTrial(Trial):
    def __init__(self,c,*args):
        super().__init__(c,*args)
        self.m.opt.ccd_iterations=c['ccd']
        mj.mj_forward(self.m,self.d)
        self.initial_overlap=max(0.,float(-self.d.contact.dist.min(initial=0)))
        self.full=self.count=0
        self.chute={}
        self.off_path=set()
        self.escaped=set()
        self.sealed=c.get("sealed",False)
    def advance(self,goal,speed):
        result=super().advance(goal,speed)
        if self.steps%round(.001/self.dt)==0 and self.d.ncon:
            self.count+=1
            self.full+=int(self.d.solver_niter.max()>=self.m.opt.iterations)
        if self.sealed and self.steps % round(.001/self.dt)==0:
            xyz=self.s.q[:,:3]
            for i in np.flatnonzero((xyz[:,2]<-29) & (xyz[:,2]>-36)):
                if i not in self.chute:
                    x,y,z=xyz[i]
                    if abs(x)<=7 and abs(y)<=15.2 and z>=-31:
                        self.chute[i]=[round(float(v),5) for v in (self.d.time,x,y,z)]
                    else:
                        self.off_path.add(i)
            # Above the outlet, all positions should stay inside the fixture.
            self.escaped.update(np.flatnonzero((xyz[:,2]>-29) & ((abs(xyz[:,0])>31)|(abs(xyz[:,1])>21))))
        return result

    def run(self,n,after_step=None):
        rs=super().run(n,after_step)
        if self.sealed:
            assert not self.off_path and not self.escaped,(self.seed,self.cfg,self.off_path,self.escaped)
            assert self.departed==self.chute.keys(),(self.seed,self.cfg,self.departed,self.chute)
            for r in rs:
                r['chute_txyz']=json.dumps({str(i):self.chute[int(i)] for i in r['exits'].split()})
        return rs

def execute(args):
    group,seed,n,folder,cap,pack_step=args
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        start=CheckedBottle(dict(group[0],step=pack_step)).pack(seed)
        loading=list(warnings)
        rows=[]
        for cfg in group:
            assert cfg['pill']==group[0]['pill']
            warnings.clear()
            sim=CheckedTrial(cfg,start,seed,cap)
            rs=sim.run(n,cfg.get('after_step'))
            for r in rs:
                r.update(packing_warnings=len(loading),trial_warnings=len(warnings),warnings=' | '.join(sorted(set(loading+warnings))),
                    batch_limit_samples=sim.full,batch_samples=sim.count,ccd=cfg['ccd'])
            rows.extend(rs)
            if cap:sim.export(folder/f"{cfg['pill']}_{cfg['name']}_s{seed}_{folder.name[-11:]}.npz",rs)
        return rows
    finally:mj.set_mju_user_warning(old)

def run(groups,seeds,n,tag,cores=10,cap=False,pack_step=.00025,ccd=150):
    start=time.time()
    groups=[[dict(c,ccd=ccd) for c in group] for group in groups]
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    path=ROOT/'results'/f'{tag}_{stamp}'
    path.mkdir()
    settings=dict(configs=groups,seeds=list(seeds),turns=n,pack_step=pack_step,capture=cap,
                  engine=mj.__version__,numpy=np.__version__,python=sys.version.split()[0],ccd=ccd)
    (path/f'config_{stamp}.json').write_text(json.dumps(settings,indent=2))
    print(path,flush=True)
    args=[(group,s,n,path,cap,pack_step) for s in seeds for group in groups]
    with ProcessPoolExecutor(max_workers=cores) as pool:
        rows=[r for rs in pool.map(execute,args) for r in rs]
    with (path/f'cycles_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(len(rows),'turns',round(time.time()-start,1),'seconds',Counter(r['warnings'] for r in rows),flush=True)
    return path
if __name__=='__main__':
    cfg=json.loads(Path(sys.argv[1]).read_text())
    run(cfg['configs'],cfg['seeds'],cfg['turns'],sys.argv[2],8,cfg['capture'],cfg['pack_step'],cfg['ccd'])
