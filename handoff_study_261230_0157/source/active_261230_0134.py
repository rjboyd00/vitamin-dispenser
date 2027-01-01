"""Straight chute, two independent, force-limited sliders. g, mm, s."""
from loading_261230_0027 import Guided,CheckedBottle,experiment,one,design,vertices,orientations,mj,np,math
from contact_261229_2305 import vec
from layout_261230_0026 import Wheel
from collections import deque
import sys

def bar(x,z,y0,y1,r,angle,stroke,limit,mu):
    # Angles measured up from the inward horizontal of each wall
    t=math.radians(angle)
    return dict(ends=[x,y0,z,x,y1,z],radius=r,axis=[-math.copysign(math.cos(t),x),0,math.sin(t)],
                stroke=stroke,limit=limit,mu=mu)

def setup(p,agitator='still',stop='free',**options):
    c=design(p,'track','cradle',**options)
    w=c['right'][0][0]
    a=b=None
    if agitator!='still':
        z=41.5
        slope=(16-w)/15
        r=1.8
        x=-w-slope*(z-37)-(r+.2)*math.hypot(1,slope)
        y0,y1=(-8.5,-4) if agitator=='toe' else (-8.5,8.5)
        angle={'lift':38,'toe':38,'rake':-21}[agitator]
        a=bar(x,z,y0,y1,r,angle,5.8,.14,c['mu'])
    if stop!='free':
        # Rounded side restraint entering from the downstream (+X) wall.
        if stop=='brake': b=bar(w+2.15,26,-8,8,2,0,3.1,.18,.65)
        elif stop=='finger': b=bar(w+1.45,23.95,-8,8,1.3,16,4.1,.18,c['mu'])
        else: raise ValueError(stop)
    c.update(name=agitator+'.'+stop,agitator=agitator,stop=stop,tools=[a,b])
    return c

class ActiveWheel(Wheel):
    def drive(self):
        super().drive()
        if not any(self.c['tools']):return
        assert self.g[-2].startswith('</body><body name="arm"')
        self.g[-2:]=['</body>']
        for tool,name in zip(self.c['tools'],('arm','pin')):
            axis=vec(tool['axis']) if tool else '1 0 0'
            self.g.append(f'<body name="{name}" gravcomp="1"><joint type="slide" axis="{axis}"/><inertial pos="0 0 0" mass="5" diaginertia="300 300 300"/>')
            if tool:
                self.g.append(f'<geom name="{name}" type="capsule" fromto="{vec(tool["ends"])}" size="{tool["radius"]}" friction="{tool["mu"]} 0 0"/>')
            self.g.append('</body>')

def ease(t):
    if t<=0:return 0.
    if t>=1:return 1.
    return .5-.5*math.cos(t*math.pi)

class ActiveTrial(Guided):
    geometry=ActiveWheel
    def __init__(self,c,*args):
        self.tools=c['tools']
        self.drive_on=False
        self.ids=[]
        super().__init__(c,*args)
        self.ids=[self.m.geom(key).id if tool else -1 for key,tool in zip(('arm','pin'),self.tools)]
        assert self.m.body('wheel').id==1 and self.m.body('arm').id==2 and self.m.body('pin').id==3 and self.m.body('p0').id==4
        self.drive_on=True

    def reset_cycle(self):
        super().reset_cycle()
        self.gate=None
        self.dwell0=self.closing=self.released=None
        self.seat_id=self.follower=-1
        self.base=round(self.angle[0]/math.tau)*math.tau
        self.peak_q=[0.,0.]
        self.peak_load=[0.,0.]
        self.touch_ms=[0,0]
        self.cap_time=[0.,0.]
        self.seat_brake_ms=self.held_ms=self.rim_ms=self.overlap_ms=self.close_ms=0
        self.max_gate_overlap=0.
        self.max_resist=0.
        self.window=deque(maxlen=10)
        self.seat_hits=set()
        self.lock_failed=False

    def hold(self,goal,dur):
        if dur==self.cfg['dwell']:self.dwell0=self.d.time
        super().hold(goal,dur)

    def shake(self,goal):
        super().shake(goal)
        if not self.drive_on:return
        t=-1 if self.dwell0 is None else self.d.time-self.dwell0
        for i,g in enumerate(self.tools):
            if not g:continue
            if i==0:
                # Two complete sweeps after the pocket arrives. 210 ms to resettle.
                phase=t%.175
                f=math.sin(math.pi*phase/.175)**2 if 0<=t<.350 else 0.
            else:
                if self.closing is not None and self.released is None and self.angle[0]-self.base>=math.radians(47):
                    self.released=self.d.time
                f=ease((t-.395)/.095) if self.released is None else 1-ease((self.d.time-self.released)/.080)
            j=i+1
            # 5 g effective slider, 2 N/mm spring and critical damping. Force-limited both ways.
            cap=g['limit']*1e6
            force=2.e6*(g['stroke']*f-self.d.qpos[j])-6325*self.d.qvel[j]
            if abs(force)>=cap:self.cap_time[i]+=self.dt
            self.d.qfrc_applied[j]=min(cap,max(-cap,force))
            self.peak_q[i]=max(self.peak_q[i],float(self.d.qpos[j]))

    def radial(self):
        r=super().radial()
        if self.reached:
            self.closing=self.d.time
            if r['seated']:self.seat_id=r['candidate']
            self.lock_failed=abs(self.d.qpos[1])>.1
        ids=[i for i in range(self.s.count) if i not in self.departed]
        v=vertices(self.cfg)@orientations(self.s.q[ids]).transpose(0,2,1)+self.s.q[ids,None,:3]
        contained=(np.hypot(v[:,:,0],v[:,:,2]-self.cfg.get("hub_z",0.)).max(axis=1)<=self.cfg.get("bore",22.5)+.05)&(np.abs(v[:,:,1]).max(axis=1)<=self.cfg['span']/2+.05)&(v[:,:,2].min(axis=1)>=self.cfg['seat']-.05)
        z,i=min((float(body[:,2].min()),idx) for idx,body in zip(ids,v) if idx!=self.seat_id)
        if self.seat_id>=0:self.follower=i
        r.update(seat_count=int(contained.sum()),follower=self.follower,next_floor_z=round(z,4) if self.seat_id>=0 else '',
                 brake_at_close_mm=round(float(self.d.qpos[2]),4),ag_at_close_mm=round(float(self.d.qpos[1]),4),
                 wait_above=int(self.reached and r['lowest_z']>37))
        return r

    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.drive_on and self.steps%round(.001/self.dt)==0:
            close=self.closing is not None and self.angle[0]-self.base<math.radians(45)
            if close or (any(self.tools) and self.dwell0 is not None and (self.released is None or self.d.time-self.released<.12)):
                self.observe_tools(close)
        return tq

    def observe_tools(self,close):
        d=self.d
        ct=d.contact
        g=ct.geom
        held=set()
        for k,key in enumerate(self.ids):
            if key<0:continue
            mask=(g[:,0]==key)|(g[:,1]==key)
            if not mask.any(): continue
            self.max_gate_overlap=max(self.max_gate_overlap,-float(ct.dist[mask].min()))
            adr=ct.efc_address[mask]
            assert (adr>=0).all()
            loads=d.efc_force[adr]*1e-6
            self.peak_load[k]=max(self.peak_load[k],float(sum(loads)))
            if loads.sum()>.002:self.touch_ms[k]+=1
            if k==1:
                held=set(int(x)-4 for x in self.m.geom_bodyid[g[mask][loads>.002]].ravel() if x>=4)
                self.seat_hits.update(held)
        if not close or self.seat_id<0:return
        self.close_ms+=1
        self.held_ms+=self.follower in held
        self.seat_brake_ms+=self.seat_id in held
        bids=self.m.geom_bodyid[g]
        following=set()
        total=other=0.
        f=np.zeros(6)
        for i in np.flatnonzero((bids[:,0]==1)|(bids[:,1]==1)):
            a,b=bids[i]
            piece=max(a,b)-4
            mj.mj_contactForce(self.m,d,i,f)
            force=(f[:3]@ct.frame[i].reshape(3,3))*(1 if b==1 else -1)*1e-6
            x,_,z=ct.pos[i]
            moment=(z-self.cfg.get("hub_z",0.))*force[0]-x*force[2]
            if ct.dim[i]>3:moment+=float(f[3:]@ct.frame[i].reshape(3,3)[:,1])*(1 if b==1 else -1)*1e-6
            total+=moment
            if piece!=self.seat_id:
                other+=moment
                if f[0]>2000:following.add(piece)
        assert abs(total-d.qfrc_constraint[0]*1e-6)<1e-4
        self.rim_ms+=bool(following)
        self.overlap_ms+=bool(following&held)
        self.window.append(-other)
        if len(self.window)==10:self.max_resist=max(self.max_resist,sum(self.window)/10)

    def extra(self):
        return dict(ag_travel=round(self.peak_q[0],4),brake_travel=round(self.peak_q[1],4),
            ag_cap_ms=round(1000*self.cap_time[0],3),brake_cap_ms=round(1000*self.cap_time[1],3),
            ag_contact_ms=self.touch_ms[0],brake_contact_ms=self.touch_ms[1],
            ag_N=round(self.peak_load[0],5),brake_N=round(self.peak_load[1],5),
            tool_overlap_mm=round(self.max_gate_overlap,5),sector_ms=self.close_ms,held_ms=self.held_ms,
            brake_on_seat=int(self.seat_id>=0 and self.seat_id in self.seat_hits),
            seat_brake_ms=self.seat_brake_ms,follower_wheel_ms=self.rim_ms,brake_wheel_ms=self.overlap_ms,
            follower_Nmm=round(float(self.max_resist),5),brake_end_mm=round(float(self.d.qpos[2]),4),
            pinch_source=self.mon.source)

SCREEN=['BC1','jp38','BG1','BK1','size00']
if __name__=='__main__':
    cases=[setup(p,a) for p in SCREEN for a in ['still','lift','toe','rake']]
    experiment('screen',cases,range(6201,6207),2,ActiveTrial,13)
