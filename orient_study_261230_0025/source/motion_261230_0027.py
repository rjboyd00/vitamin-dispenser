"""Translations in fixture coordinates. Center the drum and relock before turning."""
from loading_261230_0027 import Guided,Wheel,design,experiment,one,mj,math,np,ROOT,json,csv
from score_261229_2331 import get,score,clean,group

class Carriage(Wheel):
    sliding=True
    axes=[('along','0 1 0'),('up','0 0 1')]

class Oscillation(Guided):
    def transfer(self,new):
        a=2*int(self.s.sliding)
        b=2*int(new.sliding)
        assert a!=b and new.m.body('wheel').id==1 and new.m.body('p0').id==4
        new.d.time=self.d.time
        new.m.opt.gravity[:]=self.m.opt.gravity
        for key in ('qpos','qvel','qacc_warmstart'):
            dest=getattr(new.d,key)
            dest[:b]=0.
            dest[b:]=getattr(self.d,key)[a:]
        self.bind(new)
        self.angle=self.d.qpos[b:]
        self.velocity=self.d.qvel[b:]
        assert self.d.qpos.size==3+b+7*self.s.count
    def shift(self,goal,dur):
        self.t_start=self.d.time
        self.amplitudes={'Y':(.20,0.),'Z':(0.,.20),'YZ':(.20,.20),'zero':(0.,0.)}[self.cfg['motion']]
        fixed=self.s
        self.transfer(Carriage(self.cfg,self.s.count))
        for _ in range(round(dur/self.dt)):
            self.advance(goal,4.2)
            self.stroke=np.maximum(self.stroke,abs(self.d.qpos[:2]))
        self.return_mm=float(abs(self.d.qpos[:2]).max())
        self.return_speed=float(abs(self.d.qvel[:2]).max())
        self.lock_failed=bool(self.return_mm>=.025 or self.return_speed>=1.)
        # The exporter does not resolve rotor-to-housing collisions. Bound actual travel by solid geometry.
        assert self.stroke[0]<.4 and self.stroke[1]<.44
        if not self.lock_failed:self.transfer(fixed)
    def wave(self,t):
        u=self.cfg.get('begin',0.)
        v=self.cfg.get('finish',.44)
        if not u<t<v:return 0.,0.,0.
        w=self.cfg.get('hz',18.)*math.tau
        phase=(t-u)*w
        a,b=math.sin(phase),math.cos(phase)
        dt=min(t-u,v-t)
        g,g1,g2=1.,0.,0.
        if dt<.055:
            k=math.pi/.055
            g=(1-math.cos(dt*k))*.5
            g1=math.copysign(.5*k*math.sin(dt*k),(u+v)*.5-t)
            g2=.5*k*k*math.cos(dt*k)
        return g*a,g1*a+w*g*b,(g2-w*w*g)*a+2*w*g1*b
    def actuate(self):
        p,v,acc=self.wave(self.d.time-self.t_start)
        capped=False
        for j,A in enumerate(self.amplitudes):
            delta=A*p-self.d.qpos[j]
            self.error=max(self.error,abs(delta))
            force=50.*(A*acc-self.m.opt.gravity[1+j])+25e6*delta+57e3*(A*v-self.d.qvel[j])
            if abs(force)>=4e6:capped=True
            f=min(4e6,max(-4e6,force))
            self.d.qfrc_applied[j]=f
            self.peak=max(self.peak,abs(f)*1.e-6)
        if capped:self.force_cap+=self.dt

def choose():
    # Predefined selection. Rank 15 designs by clean commands and penalize multiple exits, pinches and stalls for ties.
    g=group(get('screen'),lambda r:tuple(r['design'].split('.')[:2]))
    assert len(g)==15 and all(len(v)==24 for v in g.values())
    def key(k):
        n,ok,s,t,e,m,p=score(g[k])
        return -ok,m,p,s+t,k
    rank=sorted(g,key=key)
    return [rank[0],next(k for k in rank if (k[0] in ('direct','shelf'))!=(rank[0][0] in ('direct','shelf')))]

def controls():
    c=design('BE1','track','scoop','Z')
    s=Carriage(c,1)
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
        s.d.qpos[:3]=[.19,-.2,angle]
        mj.mj_forward(s.m,s.d)
        assert np.allclose(s.d.xpos[1],[0,.19,-.2])
    print('Center in fixture frame at four rotation angles verified')
    for motion in ['fixed','zero','Y','Z','YZ']:
        c=design('BE1','direct','standard',motion)
        r=one((c,6010,1,Oscillation))[0]
        if motion=='fixed':sig=r['pause_signature']
        assert r['pause_signature']==sig and r['at_top']
        print(motion,*[r[k] for k in ('travel_y','travel_z','return_mm','return_mm_s','tracking_mm','peak_drive_N','status','drops')])
if __name__=='__main__':controls()
