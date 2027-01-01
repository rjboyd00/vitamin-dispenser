"""Repeat the conditional pulse experiment on untouched piles with 2 or 3 ideal rays."""
from retry_261229_1836 import (Retry,ROOT,BASE,load,mj,np,datetime,json,csv,time,
                               configs,ProcessPoolExecutor)
class Inspect(Retry):
    def middle(self):
        # Closest point from the central X ray to each projected capsule segment.
        r=self.cfg['diameter']/2
        h=self.cfg['length']/2-r
        for i,u in enumerate(self.axes()[:,1:3]):
            if i in self.departed:continue
            rel=np.array([0.,16.5])-self.s.q[i,1:3]
            t=max(-h,min(h,(rel@u)/max(u@u,1.e-12)))
            if np.linalg.norm(rel-t*u)<=r:return 1
        return 0
    def _reset(self):
        super()._reset()
        self.e.update(first_middle=-1,last_middle=-1)
    def at_inlet(self):
        self.before=self.seat()
        self.hold(self.goal,self.cfg['dwell'])
        mid=self.cfg['middle']
        self.e.update(first_ready=self.seat()['ready'],first_beams=self.beams(),first_middle=self.middle())
        status=''
        if self.e['first_beams']!=2 or (mid and not self.e['first_middle']):
            self.e['retried']=1
            self.t0=self.d.time
            before=self.before
            from sweep_261229_1833 import SweepRun
            status=SweepRun.at_inlet(self)
            self.before=before
        self.e.update(last_beams=self.beams(),last_middle=self.middle(),shifted_beams=self.beams(.5,.5),
                      lower_beams=self.beams(-.5,-.5))
        good=self.e['last_beams']==2 and (not mid or self.e['last_middle'])
        return status or ('' if good else 'unfilled')

def options():
    return [dict(c,middle=mid,name=c['name']+('_three' if mid else '_two')) for c in configs()[:2] for mid in (False,True)]
def trial(seed):
    init=load(BASE,seed)
    return [r for c in options() for r in Inspect(c,seed,init).run(5)]
if __name__=='__main__':
    seeds=list(range(901,981))
    path=ROOT/'results'/datetime.now().strftime('occupancy_%y%m%d_%H%M')
    path.mkdir()
    doc=dict(configs=options(),seeds=seeds,cycles=5,engine=mj.__version__,numpy=np.__version__)
    (path/f'config_{path.name[-11:]}.json').write_text(json.dumps(doc,indent=2))
    print(path,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=[r for records in pool.map(trial,seeds) for r in records]
    with (path/f'cycles_{path.name[-11:]}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    print(len(rows),'attempts',round(time.time()-start,1),'s',flush=True)
