"""Run paired bottle starts. MuJoCo units mm, g, s. Forces divide by 1e6 and torques by 1e9."""
from contact_261229_2305 import BASE, Mechanics, ROOT, mj, np, time, json, pi, Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
import argparse, csv, math, os

class Monitor:
    def __init__(self, sim):
        self.s=sim
        self.ids=sim.m.geom_bodyid
        self.g=sim.pill_geom
        self.drives=np.nonzero((self.ids>=1)&(self.ids<=3))[0]
        self.reset()
    def reset(self):
        self.consecutive={}
        self.longest=[0.,0.,0.]
        self.load=0.
        self.source=''
        self.worst=0.
        self.rotor_overlap=0.
        self.tracking=0.
    def observe(self,dt):
        d=self.s.d
        if not d.ncon:
            self.consecutive={}
            return
        ct=d.contact
        rotor=(self.ids[ct.geom]==1).any(axis=1)
        if rotor.any():self.rotor_overlap=max(self.rotor_overlap,-float(ct.dist[rotor].min()))
        # Elliptic cone. First constraint entry at each contact is normal force.
        adr=ct.efc_address
        loads=d.efc_force[adr]
        self.worst=max(self.worst,-float(ct.dist.min()))
        # Sum the force vector per opposing body. This reduces sensitivity to a
        # single physical contact splitting across neighboring convex patches.
        if loads.max()<.025e6:
            self.consecutive={}
            return
        strong=np.flatnonzero((loads>=.004e6)&(adr>=0))
        bodies=self.ids[ct.geom[strong]]
        seen={}
        for b,i in zip(bodies,strong):
            if min(b) not in (1,2,3):continue
            for j in (0,1):
                if b[j]>=4:seen.setdefault(b[j],{})
        now={}
        if seen:
            for b,i in zip(bodies,strong):
                for j in (0,1):
                    if b[j] not in seen:continue
                    forces=seen[b[j]]
                    k=b[1-j]
                    force=ct.frame[i,:3]*((1 if j==1 else -1)*loads[i]*1e-6)
                    forces[k]=forces.get(k,0)+force
        for pill,forces in seen.items():
            cons=[]
            for body,vector in forces.items():
                mag=float(np.linalg.norm(vector))
                if mag>=.25:cons.append((body,vector/mag,mag))
            top=0.
            for a,u,p in cons:
                if a not in (1,2,3):continue
                for b,v,q in cons:
                    if a!=b and u@v < -.5 and min(p,q)>top:
                        top=min(p,q)
                        if top>self.load:
                            self.load=top
                            self.source=('rotor' if a==1 else 'agitator' if a==2 else 'brake')+'_'+('frame' if b==0 else 'pill' if b>=4 else 'moving')
            for i,threshold in enumerate((.25,.5,1.0)):
                if top>=threshold:
                    k=(pill,i)
                    now[k]=self.consecutive.get(k,0.)+dt
                    self.longest[i]=max(self.longest[i],now[k])
        self.consecutive=now

class Run:
    def hold(self,goal,dur):
        for _ in range(round(dur/self.dt)):self.advance(goal,4.2)
    def partturn(self,goal):
        start=self.d.time
        speed=self.cfg['omega']
        block=round(.2/self.dt)
        window=[]
        capped=0
        for i in range(round((abs(goal-self.angle[0])/speed+1.1)/self.dt)):
            tq=self.advance(goal,speed)
            t=self.angle[0]
            capped+=tq>=self.limit*.9
            window.append((t,capped))
            if len(window)>block:
                last,cnt=window[-block-1]
                if t-last<math.radians(2) and capped-cnt>=.9*block:
                    return 'stall'
            if abs(goal-t)<.002 and abs(self.velocity[0])<.3:return ''
        return 'timeout'
