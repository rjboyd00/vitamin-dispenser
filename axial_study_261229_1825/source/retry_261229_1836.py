"""Exploratory control. Detect occupancy near both pocket ends, retry once, or stop."""
from sweep_261229_1833 import (SweepRun,blade,case,ROOT,BASE,load,mj,np,
    time,datetime,json,csv,ProcessPoolExecutor)

class Retry(SweepRun):
    def beams(self,dy=0,dz=0):
        # Ideal through beams along X, viewed in the YZ plane. No optical noise.
        ids=[i for i in range(self.s.count) if i not in self.departed]
        radius=self.cfg['diameter']/2
        h=self.cfg['length']/2-radius
        yz=self.s.q[ids,1:3]
        axes=self.axes()[ids,1:3]
        hits=0
        for y in [-7.5,7.5]:
            rel=np.array([y+dy,16.5+dz])-yz
            proj=(rel*axes).sum(axis=1)/np.maximum(1e-12,(axes**2).sum(axis=1))
            nearest=rel-np.clip(proj,-h,h)[:,None]*axes
            hits+=int((np.linalg.norm(nearest,axis=1)<=radius).any())
        return hits
    def at_inlet(self):
        self.before=self.seat()
        self.hold(self.goal,self.cfg['dwell'])
        seat=self.seat()
        self.e.update(first_ready=seat['ready'],first_beams=self.beams(),retried=0)
        # One more pulse of the same duration only if either opening looks vacant.
        status=''
        if self.e['first_beams']!=2:
            self.e['retried']=1
            self.t0=self.d.time
            before=self.before
            status=super().at_inlet()
            self.before=before
        self.e['last_beams']=self.beams()
        self.e['shifted_beams']=self.beams(.5,.5)
        self.e['lower_beams']=self.beams(-.5,-.5)
        return status or ('' if self.e['last_beams']==2 else 'unfilled')
    def _reset(self):
        super()._reset()
        self.e.update(first_ready=-1,first_beams=-1,retried=0,last_beams=-1,
                      shifted_beams=-1,lower_beams=-1)

def trial(args):
    seed,cfgs,n=args
    init=load(BASE,seed)
    return [row for cfg in cfgs for row in Retry(cfg,seed,init).run(n)]
def configs():
    return [case(n,23.4,blade=b) for n,b in [('pulse',None),('pulse_nudge',blade('right',3.5)),
                                                 ('pulse_sweep',blade('left',0,limit=.055))]]
def run(cfgs,seeds,cycles,tag,cores):
    path=ROOT/'results'/datetime.now().strftime(tag+'_%y%m%d_%H%M')
    path.mkdir()
    doc=dict(configs=cfgs,seeds=list(seeds),cycles=cycles,engine=mj.__version__,numpy=np.__version__)
    (path/f'config_{path.name[-11:]}.json').write_text(json.dumps(doc,indent=2))
    print(path,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=cores) as pool:
        rows=[r for records in pool.map(trial,[(s,cfgs,cycles) for s in seeds]) for r in records]
    with (path/f'cycles_{path.name[-11:]}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    print(len(rows),'attempts',round(time.time()-start,1),'s',flush=True)

if __name__=='__main__':run(configs(),range(801,865),5,'retry',6)
