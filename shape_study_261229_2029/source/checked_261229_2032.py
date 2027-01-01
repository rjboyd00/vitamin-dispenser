"""Collision-audited runs. Hold initial gravity packs fixed across all comparisons."""
from trials_261229_2030 import *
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
    def advance(self,goal,speed):
        result=super().advance(goal,speed)
        if self.steps%round(.001/self.dt)==0 and self.d.ncon:
            self.count+=1
            self.full+=int(self.d.solver_niter.max()>=self.m.opt.iterations)
        return result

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
    if sys.argv[1]=='examples':
        run([[design(p,'reference'),design(p,'rails')] for p in PILLS],[1101],1,'examples',4,True)
    else:
        cfg=json.loads(Path(sys.argv[1]).read_text())
        run(cfg['configs'],cfg['seeds'],cfg['turns'],sys.argv[2],10,cfg['capture'],cfg['pack_step'],cfg['ccd'])
