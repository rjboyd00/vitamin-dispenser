"""Test the vertical escapement, through the entrance plane of an ideal collector.
Millimetres, grams, seconds. 1 force unit = 1 microNewton.
"""
import numpy as np, mujoco as mj, csv, sys, pathlib
from math import cos,sin,pi
TAG='261230_0202'
class Stand:
    def __init__(self,seed,span=3.5,offset=0.,mu=.3,dt=.0002,diam=9.3,nominal=23.30,width=8.53):
        rng=np.random.default_rng(seed)
        self.dt=dt
        self.lengths=rng.uniform(nominal-.4,nominal+.4,4)
        self.widths=rng.uniform(width-.15,width+.15,4)
        z=nominal+offset
        xml=f'''<mujoco><option gravity="0 0 -9810" timestep="{dt}" integrator="implicitfast" iterations="60" tolerance="1e-10"/>
        <default><geom friction="{mu} 0.005 0.001" solref="0.0007 1" solimp=".98 .995 .02" contype="1" conaffinity="2"/></default><worldbody>'''
        for j in range(16):
            a=j*pi/8
            xml+=f'<geom type="box" size="1.0 1.15 64" pos="{(diam/2+1)*cos(a)} {(diam/2+1)*sin(a)} 52" quat="{cos(a/2)} 0 0 {sin(a/2)}"/>'
        xml+=f'''<body name="floor"><joint type="slide" axis="0 1 0"/>
        <geom type="box" size="5.5 5.5 .6" pos="0 -11 -.6" mass="4"/></body>
        <body name="fork"><joint type="slide" axis="0 1 0"/>'''
        for x in [-span,span]:
            xml+=f'<geom type="capsule" fromto="{x} -17 {z} {x} -6 {z}" size=".5" mass="2"/>'
        xml+='</body>'
        h=1
        for n,(l,d) in enumerate(zip(self.lengths,self.widths)):
            r=(diam-d)/2
            x,y=r*rng.uniform(-.52,.52,2)
            a,b=rng.uniform(-.17,.17,2)*r/(l-d)
            xml+=f'''<body name="piece{n}" pos="{x} {y} {h+l/2}" quat="1 {a} {b} 0"><freejoint/>
            <geom type="capsule" size="{d/2} {(l-d)/2}" mass=".75" contype="2" conaffinity="3"/></body>'''
            h+=l+1
        self.xml=xml+'''</worldbody><actuator>''' + ''.join(f'<position joint="j{i}" kp="60000" kv="950" forcerange="-250000 250000"/>' for i in range(2))+'''</actuator></mujoco>'''
        for j in range(2): self.xml=self.xml.replace('<joint type="slide"',f'<joint name="j{j}" type="slide"',1)
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
        self.data.qpos[0]=11
        mj.mj_forward(self.model,self.data)
        assert self.data.ncon==0
    def run(self,mode,seed,trace=None):
        m,d=self.model,self.data
        exited=set()
        for c in range(3):
            misses=0; worst=0; crossings=[]; blocked=False; intrusion=False; maxstep=0
            for i in range(round(.48/self.dt)):
                t=i*self.dt
                floor=np.interp(t,[0,.15,.21,.29,.35],[11,11,0,0,11])
                fork=np.interp(t,[0,.05,.11,.37,.43],[0,0,11,11,0]) if mode!='none' else 0.
                d.ctrl[:]=floor,fork
                mj.mj_step(m,d)
                if d.ncon: worst=min(worst,d.contact.dist.min())
                y,p=d.qpos[:2]
                if .14<t<.15 and abs(p-fork)>.15: blocked=True
                if .36<t<.37 and abs(y-11)>.15: blocked=True
                q=d.qpos[2:].reshape(-1,7)
                top=q[:,2]+self.widths/2+(self.lengths-self.widths)/2*np.abs(1-2*(q[:,4]**2+q[:,5]**2))
                bot=2*q[:,2]-top
                if .21<t<.29 and mode!='none' and c+1 not in exited and bot[c+1]<0: intrusion=True
                for k,Z in enumerate(top):
                    if Z < -2 and k not in exited:
                        exited.add(k);crossings.append((k,round(t,5)))
                    if Z>-15: maxstep=max(maxstep,np.linalg.norm(d.qvel[2+6*k:5+6*k])*self.dt)
                if trace is not None and i%round(.005/self.dt)==0:
                    trace.writerow([c+1,round(t,4),round(y,3),round(p,3),*np.round(bot,3),*np.round(top,3)])
            yield [mode,seed,c+1,len(crossings),str(crossings),int(blocked),int(intrusion),round(-worst,4),round(maxstep,3),int(d.warning.number.sum()),self.dt,*np.round(self.lengths,3),*np.round(self.widths,3)]
if __name__=='__main__':
    modes={'none':{},'narrow':dict(span=2.85),'fork':{},'wide':dict(span=3.85),'low':dict(mu=.14),'high':dict(mu=.58),'fine':dict(dt=.0001),'short':dict(width=7.65,nominal=21.7,offset=1.6),'retuned':dict(width=7.65,nominal=21.7,diam=8.4,span=3.35)}
    with open(f'cycles_{TAG}.csv','w') as out:
        w=csv.writer(out)
        w.writerow('mode seed cycle exits times blocked intrusion penetration_mm step_mm warnings dt L1 L2 L3 L4 D1 D2 D3 D4'.split())
        for mode,params in modes.items():
            for seed in range(8):
                stand=Stand(seed,**params)
                if seed==0:
                    pathlib.Path(f'{mode}_{TAG}.xml').write_text(stand.xml)
                    with open(f'trace_{mode}_{TAG}.csv','w') as f:
                        trace=csv.writer(f)
                        trace.writerow('cycle time floor fork bottom1 bottom2 bottom3 bottom4 top1 top2 top3 top4'.split())
                        w.writerows(stand.run(mode,seed,trace))
                else: w.writerows(stand.run(mode,seed))
            out.flush()
            print(mode,flush=True)
