"""Test the vertical escapement, including a single radial pocket.
Millimetres, grams, seconds. 1 force unit = 1 microNewton.
"""
import numpy as np, mujoco as mj, csv, sys, pathlib
from math import cos,sin,pi,atan2,hypot
TAG='261230_0206b'
class Stand:
    def __init__(self,seed,span=3.5,offset=0.,mu=.3,dt=.0002,diam=9.3,nominal=23.30,width=8.53,guide=True):
        rng=np.random.default_rng(seed)
        self.dt=dt
        self.lengths=rng.uniform(nominal-.4,nominal+.4,4)
        self.widths=rng.uniform(width-.15,width+.15,4)
        z=nominal+offset
        xml=f'''<mujoco><option gravity="0 0 -9810" timestep="{dt}" integrator="implicitfast" iterations="60" tolerance="1e-10"/>
        <default><geom friction="{mu} 0.005 0.001" solref="0.0007 1" solimp=".98 .995 .02" contype="1" conaffinity="2"/></default><worldbody>'''
        for j in range(16):
            a=j*pi/8
            base=116 if guide else 0
            b=atan2(14,36)
            r=diam/2+7+cos(b)
            if guide:
                xml+=f'<geom type="box" size="1 1.3 58" pos="{(diam/2+1)*cos(a)} {(diam/2+1)*sin(a)} 58" quat="{cos(a/2)} 0 0 {sin(a/2)}"/>'
            xml+=f'<geom type="box" size="1 4.0 {hypot(7,18)}" pos="{r*cos(a)} {r*sin(a)} {base+18-sin(b)}" quat="{cos(a/2)*cos(b/2)} {-sin(a/2)*sin(b/2)} {cos(a/2)*sin(b/2)} {sin(a/2)*cos(b/2)}"/>'
            xml+=f'<geom type="box" size="1 4.0 {(230-base)/2}" pos="{(diam/2+15)*cos(a)} {(diam/2+15)*sin(a)} {151+base/2}" quat="{cos(a/2)} 0 0 {sin(a/2)}"/>'
        xml+=f'''<body name="floor"><joint type="slide" axis="0 1 0"/>
        <geom type="box" size="5.5 5.5 .6" pos="0 -11 -.6" mass="4"/></body>
        <body name="fork"><joint type="slide" axis="0 1 0"/>'''
        for x in [-span,span]:
            if not guide: x+=40
            xml+=f'<geom type="capsule" fromto="{x} -17 {z} {x} -6 {z}" size=".5" mass="2"/>'
        xml+='</body>'
        for j in range(48):
            if min(j,48-j)<2 or abs(j-24)<5: continue
            a=j*pi/24
            xml+=f'<geom type="box" size="8 2.36 .7" pos="0 {-34.2*sin(a)} {-36+34.2*cos(a)}" quat="{cos(a/2)} {sin(a/2)} 0 0"/>'
        xml+='''<body name="drum" pos="0 0 -36"><joint name="turn" type="hinge" axis="1 0 0"/>
        <inertial pos="0 0 0" mass="24" diaginertia="13068 6700 6700"/>
        <geom type="box" size="6.4 6.4 1" pos="0 0 6"/>'''
        for sign in [-1,1]:
            xml+=f'<geom type="box" size="6.4 .75 12.65" pos="0 {sign*5.65} 19.65"/>'
            xml+=f'<geom type="box" size=".75 4.9 12.65" pos="{sign*5.65} 0 19.65"/>'
        xml+='</body>'
        h=1
        for n,(l,d) in enumerate(zip(self.lengths,self.widths)):
            r=(diam-d)/2
            x,y=r*rng.uniform(-.52,.52,2)
            a,b=rng.uniform(-.17,.17,2)*r/(l-d)
            u=rng.normal(size=4)
            x,y=rng.uniform(-4.2,4.2,2)
            xml+=f'''<body name="piece{n}" pos="{x} {y} {166+n*25}" quat="{u[0]} {u[1]} {u[2]} {u[3]}"><freejoint/>
            <geom type="capsule" size="{d/2} {(l-d)/2}" mass=".75" contype="2" conaffinity="3"/></body>'''
            h+=l+1
        self.xml=xml+'''</worldbody><actuator>''' + ''.join(f'<position joint="j{i}" kp="60000" kv="950" forcerange="-250000 250000"/>' for i in range(2))+'''<position joint="turn" kp="80000000" kv="2000000" forcerange="-30000000 30000000"/></actuator></mujoco>'''
        for j in range(2): self.xml=self.xml.replace('<joint type="slide"',f'<joint name="j{j}" type="slide"',1)
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
        self.data.qpos[0]=11
        mj.mj_forward(self.model,self.data)
        assert self.data.ncon==0
    def run(self,mode,seed,trace=None):
        m,d=self.model,self.data
        d.ctrl[:]=11,0,0
        # 0.6 seconds of matched gravity loading, then 1.5 s of optional
        # 20 Hz shaking in frame coordinates, followed by a 0.25 s pause.
        initial_overlap=0.
        amplitude={'soft':1.2,'hard':2.5}.get(mode,0.)
        for j in range(round(2.35/self.dt)):
            t=j*self.dt-.6
            wave=amplitude*(40*pi)**2*sin(40*pi*t) if 0<t<1.5 else 0
            m.opt.gravity[:]=(.6*wave,0,-9810+.8*wave)
            mj.mj_step(m,d)
            if d.ncon: initial_overlap=min(initial_overlap,d.contact.dist.min())
        print(mode,seed,"settle max penetration",round(-initial_overlap,4),"min center",round(min(d.qpos[5::7]),2))
        exited=set()
        for c in range(3):
            if c>0:
                # Fixed shake between cycles. No ground-truth feedback.
                d.ctrl[:]=11,0,0
                for j in range(round(1.75/self.dt)):
                    t=j*self.dt
                    wave=amplitude*(40*pi)**2*sin(40*pi*t) if 0<t<1.5 else 0
                    m.opt.gravity[:]=(.6*wave,0,-9810+.8*wave)
                    mj.mj_step(m,d)
                    if d.ncon: initial_overlap=min(initial_overlap,d.contact.dist.min())
                print("between",seed,c,round(-initial_overlap,4))
            pinched=False; turn_lag=0.; worst=0; crossings=[]; blocked=False; intrusion=False; maxstep=0
            for i in range(round(1.50/self.dt)):
                t=i*self.dt
                floor=np.interp(t,[0,.15,.21,.29,.35],[11,11,0,0,11])
                fork=np.interp(t,[0,.05,.11,.41,.47],[0,0,11,11,0]) if mode!='bare' else 0.
                angle=np.interp(t,[0,.47,.87,1.00,1.40],[0,0,pi,pi,0])
                d.ctrl[:]=floor,fork,angle
                mj.mj_step(m,d)
                if d.ncon: worst=min(worst,d.contact.dist.min())
                y,p=d.qpos[:2]
                if .145<t<.15 and abs(p-fork)>.15: blocked=True
                if .402<t<.41 and abs(y-11)>.15: blocked=True
                if .43<t<.46 or .97<t<1. or 1.49<t<1.5: turn_lag=max(turn_lag,abs(d.qpos[2]-angle))
                if .05<t<.15 and d.ncon and ((d.contact.geom==int(m.body("fork").geomadr[0])).any() or (d.contact.geom==int(m.body("fork").geomadr[0])+1).any()): pinched=True
                q=d.qpos[3:].reshape(-1,7)
                top=q[:,2]+self.widths/2+(self.lengths-self.widths)/2*np.abs(1-2*(q[:,4]**2+q[:,5]**2))
                bot=2*q[:,2]-top
                if .21<t<.29 and mode!='bare' and c+1 not in exited and bot[c+1]<0: intrusion=True
                for k,Z in enumerate(top):
                    if Z < -80 and k not in exited:
                        exited.add(k);crossings.append((k,round(t,5)))
                    if Z>-80: maxstep=max(maxstep,np.linalg.norm(d.qvel[3+6*k:6+6*k])*self.dt)
                if trace is not None and i%round(.005/self.dt)==0:
                    trace.writerow([c+1,round(t,4),round(y,3),round(p,3),round(d.qpos[2],4),*np.round(q[:,1],3),*np.round(bot,3),*np.round(top,3)])
            yield [mode,seed,c+1,len(crossings),str(crossings),int(blocked),-1,round(-worst,4),round(maxstep,3),int(d.warning.number.sum()),self.dt,int(pinched),round(turn_lag,4),*np.round(self.lengths,3),*np.round(self.widths,3)]
if __name__=='__main__':
    modes={'hard':{}}
    with open(f'agitate_cycles_261230_0206.csv','w') as out:
        w=csv.writer(out)
        w.writerow('mode seed cycle exits times blocked intrusion penetration_mm step_mm warnings dt early_contact turn_lag L1 L2 L3 L4 D1 D2 D3 D4'.split())
        for mode,params in modes.items():
            for seed in range(5,15):
                stand=Stand(seed,**params)
                if seed==5:
                    pathlib.Path(f'agitate_{mode}_261230_0206.xml').write_text(stand.xml)
                    with open(f'trace_agitate_{mode}_261230_0206.csv','w') as f:
                        trace=csv.writer(f)
                        trace.writerow('cycle time floor fork angle y1 y2 y3 y4 bottom1 bottom2 bottom3 bottom4 top1 top2 top3 top4'.split())
                        w.writerows(stand.run(mode,seed,trace))
                else: w.writerows(stand.run(mode,seed))
            out.flush()
            print(mode,flush=True)
