"""Measure the long-axis angle independently of exit success, including missed feeds."""
from layout_261230_0026 import Wheel,design,CHUTES,CAVITIES,PROFILES
from batch_261229_2305 import CheckedTrial,CheckedBottle
from trial_261229_2305 import orientations
from tilt_261229_2330 import mj,math,np,ROOT,json,datetime,csv,io,ProcessPoolExecutor,time,sys,traceback
from profiles_261229_2304 import vertices

class Guided(CheckedTrial):
    geometry=Wheel
    def __init__(self,c,initial,seed,capture=False):
        super().__init__(c,initial,seed,capture)
        self.gate=None
        self.tick=round(.002/self.dt)
        self.sample=False
        self.reset_cycle()
    def reset_cycle(self):
        self.reached=False
        self.axes_used=0
        self.stroke=np.zeros(2)
        self.peak=self.force_cap=self.error=self.return_mm=self.return_speed=0.
        self.before=None
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.gate is None and self.steps%self.tick==0:
            i=self.s.q[:,2].argmin() if not self.departed else self.nearest()[0]
            if self.s.q[i,2]<=30:
                self.gate=(int(i),round(float(self.d.time),5),self.axis(i))
        return tq
    def axis(self,i):
        m=np.empty(9)
        mj.mju_quat2Mat(m,self.s.q[i,3:])
        return round(math.degrees(math.acos(min(1.,abs(m[5])))),3)
    def nearest(self):
        ids=[i for i in range(self.s.count) if i not in self.departed]
        i=ids[self.s.q[ids,2].argmin()]
        return i,self.axis(i),float(self.s.q[i,2])
    def hold(self,goal,dur):
        if dur==self.cfg['dwell']:
            self.reached=True
            self.before=self.nearest()
            if self.cfg['motion']!='fixed':
                self.shift(goal,dur)
                return
        super().hold(goal,dur)
    def radial(self):
        r=super().radial()
        i,a,z=self.nearest()
        c=self.cfg
        closest=r['candidate']
        v=vertices(c)@orientations(self.s.q[[closest]])[0].T+self.s.q[closest,:3]
        # A seat requires a whole body in the bore and between pocket ends above the drum center.
        seated=(self.reached and r['margin_mm']>=-.05 and abs(v[:,1]).max()<=c['span']/2+.05
                and v[:,2].min()>=c['seat']-.05)
        u=self.before or ('','','')
        k,t,b=self.gate or ('','','')
        r.pop('axis_error_deg')
        r.update(arrival_id=k,arrival_s=t,arrival_deg=b,at_top=int(self.reached),start_id=u[0],start_deg=u[1],
            start_z=u[2],lowest_id=i,lowest_deg=a,lowest_z=round(z,4),candidate_deg=self.axis(closest),
            near_aligned=int(self.reached and z<=25 and a<=15),
            seated=int(seated),travel_y=round(self.stroke[0],6),travel_z=round(self.stroke[1],6),
            peak_drive_N=round(self.peak,6),saturated_ms=round(1000*self.force_cap,4),
            tracking_mm=round(self.error,6),return_mm=round(self.return_mm,6),return_mm_s=round(self.return_speed,6))
        return r

def one(args):
    c,seed,n,trial=args
    warning=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warning.append)
    try:
        poses=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(seed)
        q=trial(c,poses,seed)
        seq=q.run(n)
        assert not warning and not q.full,(warning,q.full)
        for r in seq:
            r.update(warnings=' | '.join(warning),batch_limit_samples=q.full)
        return seq
    finally:mj.set_mju_user_warning(old)

def experiment(tag,configs,seeds,n=1,trial=Guided,workers=12):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/'results'/f'{tag}_{stamp}';folder.mkdir()
    print(folder,flush=True)
    t=time.monotonic()
    jobs=[(c,i,n,trial) for c in configs for i in seeds]
    assert len({(c['pill'],c['name'],i) for c,i,_,_ in jobs})==len(jobs)
    spec=dict(configs=configs,seeds=list(seeds),turns=n,pack_step=.00025,pack_mu=.3,
              engine=mj.__version__,python=sys.version.split()[0],numpy=np.__version__)
    (folder/f'config_{stamp}.json').write_text(json.dumps(spec,indent=2))
    np.random.default_rng(31).shuffle(jobs)
    out=io.StringIO(newline='');writer=None;turns=0
    # Keep completed sequences available for deterministic recovery on interruption.
    cache=ROOT/'checks'/f'partial_{tag}_{stamp}.jsonl'
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for j,seq in enumerate(pool.map(one,jobs),1):
            if writer is None:
                writer=csv.DictWriter(out,fieldnames=seq[0].keys());writer.writeheader()
            writer.writerows(seq);turns+=len(seq)
            with cache.open('a') as h:h.write(json.dumps(seq)+'\n')
            if j%100==0:print(j,len(jobs),turns,round(time.monotonic()-t,1),flush=True)
    f=folder/f'cycles_{stamp}.csv'
    with f.open('x',newline='') as h:h.write(out.getvalue())
    assert f.read_bytes()==out.getvalue().encode()
    print('sequences',j,'turns',turns,'seconds',round(time.monotonic()-t,1),flush=True)

if __name__=='__main__':
    cases=[design(p,a,b) for p in ['jp36','BA1','BE1','oil'] for a in CHUTES for b in CAVITIES]
    experiment('screen',cases,range(6101,6107))
