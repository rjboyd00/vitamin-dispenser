"""Axial drum study. Units mm, g, s. Positive Y points away from the dial."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import csv, json, math, time
import numpy as np
import mujoco as mj
from contact_261229_2305 import Mechanics, BASE, ROOT
from monitor_261229_2305 import Run, Monitor

PI=math.pi
TIMED=next(item for item in json.loads((ROOT/'checks/config_261229_1649.json').read_text())['configs']
           if item['name']=='pause_long')

class Axial(Run):
    def bind(self,sim):
        self.s=sim
        self.m,self.d=sim.m,sim.d
        self.angle,self.velocity=self.d.qpos,self.d.qvel
        self.mon.s=sim
        angle=math.radians(self.cfg.get('tilt',0.))
        self.gy=9810*math.sin(angle)
        self.gz=-9810*math.cos(angle)
    def shake(self,goal):
        rel=(self.angle[0]+PI/2)%(2*PI)-PI/2
        if abs(rel)<.03:
            if abs((goal+PI)%(2*PI)-PI)<.03:
                if not hasattr(self,'t0'):self.t0=self.d.time
                target=float(self.d.time-self.t0<self.cfg['cutoff'])
            else:target=0.
        else:
            if rel<-.05 and hasattr(self,'t0'):del self.t0
            target=float(rel<0 or rel>4.45)
        self.envelope+=min(self.dt/.07,max(-self.dt/.07,target-self.envelope))
        a=max(.00001,float(self.max_accel*self.envelope))
        t=self.freq*self.d.time
        self.m.opt.gravity[2]=self.gz+a*math.sin(t)
        self.m.opt.gravity[1]=self.gy+a*self.side*math.cos(t)
    def advance(self,goal,speed):
        self.shake(goal)
        if self.s.sliding:self.actuate()
        w=max(-speed,min(speed,80*(goal-self.angle[0])))
        tq=min(self.limit,max(-self.limit,(w-self.velocity[0])*5e6))
        self.d.qfrc_applied[len(self.s.axes) if self.s.sliding else 0]=tq
        mj.mj_step(self.m,self.d)
        self.steps+=1
        if self.steps%round(.001/self.dt)==0:self.mon.observe(.001)
        if self.steps%round(.005/self.dt)==0:self.departed.update(np.flatnonzero(self.s.q[:,2]<-32).tolist())
        if self.capture and self.steps%round(.005/self.dt)==0:self.save()
        return tq
