"""Compare a timed shake with continuous drive. No capsule state is used for control."""
from confirm_261229_1647 import *

class PulseRun(Run):
    def __init__(self,*args):
        super().__init__(*args)
        self.envelope=1.
        self.max_accel=self.accel
    def advance(self,goal,speed):
        cutoff=self.cfg['cutoff']
        rel=(self.angle[0]+math.pi/2)%(2*math.pi)-math.pi/2
        # The vibration ramps down over a 0.07 s interval around the load dwell.
        # It returns as the empty pocket comes back toward the closed rest position.
        if self.cfg.get('continuous'):target=1.
        else:
            if self.cfg['cutoff']>0 and abs(rel)<.03:
                if abs((goal+pi)%(2*pi)-pi)<.03:
                    if not hasattr(self,'t0'):self.t0=self.d.time
                    target=float(self.d.time-self.t0<cutoff)
                else:target=0.
            else:
                if rel<-.05 and hasattr(self,'t0'):del self.t0
                target=float(rel<min(cutoff,0.) or rel>4.45)
        self.envelope+=np.clip(target-self.envelope,-self.dt/.07,self.dt/.07)
        self.accel=max(.00001,float(self.max_accel*self.envelope))
        return super().advance(goal,speed)

def study(job):
    configs,seed,n=job
    start=load(BASE,seed)
    return [row for c in configs for row in PulseRun(c,seed,start).run(n)]

def experiment(configs,seeds,n,tag,cores=8):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/'results'/f'{tag}_{stamp}'
    folder.mkdir()
    (folder/f'config_{stamp}.json').write_text(json.dumps(dict(configs=configs,seeds=seeds,cycles=n,engine=mj.__version__,numpy=np.__version__),indent=2))
    with ProcessPoolExecutor(max_workers=cores) as pool:rows=[r for group in pool.map(study,[(configs,s,n) for s in seeds]) for r in group]
    with (folder/f'cycles_{stamp}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(folder,len(rows),flush=True)
if __name__=='__main__':
    cfg=chosen()[-1]
    cases=[dict(cfg,name='continuous',continuous=True,cutoff=0.),
           dict(cfg,name='before',cutoff=-.37,dwell=.15),
           dict(cfg,name='at_load',cutoff=0.,dwell=.18),
           dict(cfg,name='later',cutoff=.15,dwell=.33),
           dict(cfg,name='longer',cutoff=.38,dwell=.56)]
    experiment(cases,list(range(201,225)),3,'pulse')
