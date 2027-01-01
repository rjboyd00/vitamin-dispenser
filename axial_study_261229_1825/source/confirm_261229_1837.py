"""Independent comparison registered after ranking the six candidates."""
from comparison_261229_1835 import designs
from sweep_261229_1833 import SweepRun,ROOT,BASE,load,mj,np,time,datetime,json,csv,ProcessPoolExecutor

class ContactAudit(SweepRun):
    def _reset(self):
        super()._reset()
        self.e.update(rotor_overlap_mm=0.,blade_overlap_mm=0.,dwell_overlap_mm=0.,
                      max_solver_steps=0,full_iter_samples=0,contact_samples=0)
    def advance(self,goal,speed):
        torque=super().advance(goal,speed)
        if self.steps%round(.001/self.dt)==0 and self.d.ncon:
            ct=self.d.contact
            bodies=self.mon.ids[ct.geom]
            depth=-ct.dist
            for bid,key in [(1,'rotor_overlap_mm'),(2,'blade_overlap_mm')]:
                if bid==2 and (not self.b or self.s is self.fixed):continue
                mask=(bodies[:,0]==bid)|(bodies[:,1]==bid)
                self.e[key]=max(self.e[key],depth[mask].max(initial=0.))
            if hasattr(self,'dwell_start') and self.d.time-self.dwell_start<=self.cfg['dwell']:
                self.e['dwell_overlap_mm']=max(self.e['dwell_overlap_mm'],depth.max())
            nit=int(self.d.solver_niter.max())
            self.e['max_solver_steps']=max(self.e['max_solver_steps'],nit)
            self.e['full_iter_samples']+=int(nit>=self.m.opt.iterations)
            self.e['contact_samples']+=1
        return torque

def trial(seed):
    init=load(BASE,seed)
    return [r for c in designs()[:4] for r in ContactAudit(c,seed,init).run(5)]
def main():
    seeds=list(range(901,981))
    path=ROOT/'results'/datetime.now().strftime('confirm_%y%m%d_%H%M')
    path.mkdir()
    doc=dict(configs=designs()[:4],seeds=seeds,cycles=5,engine=mj.__version__,numpy=np.__version__,
             primary='nudge_slide vs plain, fraction of full five-turn clean sequences',replay=False)
    (path/f'config_{path.name[-11:]}.json').write_text(json.dumps(doc,indent=2))
    print(path,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=9) as pool:
        rows=[r for records in pool.map(trial,seeds) for r in records]
    with (path/f'cycles_{path.name[-11:]}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    print(len(rows),'attempts',round(time.time()-start,1),'s',flush=True)
if __name__=='__main__':main()
