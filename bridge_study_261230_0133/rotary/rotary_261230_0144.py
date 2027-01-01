"""Matched rotary chute experiments. Units mm, g, s. The metering drum is unchanged."""
from pathlib import Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
import sys, math, csv, json, argparse, time
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'source'))
from fresh_261230_0138 import FRESH,plan
from layout_261230_0026 import Wheel
from loading_261230_0027 import Guided,one,mj
from contact_261229_2305 import vec

KEYS=('eccentric','staggered')
TAU=2*math.pi

def config(p,key):
    c=plan(p,'still','free')
    assert key in KEYS and c['dwell']==.56 and c['chute']=='track'
    w=c['right'][0][0]
    slope=(16-w)/15
    normal=np.array([1.,slope])/math.hypot(1,slope)
    tangent=np.array([normal[1],-normal[0]])
    z=43.5
    recess=2.80
    x=-w-slope*(z-37)-recess/normal[0]
    # At zero angle each rounded lobe sits behind the sloped wall.
    rim=3.9
    ecc=2.6
    # mm extent along the shaft, and angular offset in degrees.
    parts=[(-6.25,6.25,0.)] if key=='eccentric' else [(-6.25,-4.4,-48.),(4.4,6.25,48.)]
    lobes=[]
    for y0,y1,angle in parts:
        phase=math.radians(angle)
        dx,dz=-ecc*(normal*math.cos(phase)+tangent*math.sin(phase))
        lobes.append(dict(ends=[dx,y0,dz,dx,y1,dz],phase=phase,radius=rim))
    c.update(name=key,axle=[x,0,z],recess=recess,ecc=ecc,lobes=lobes,cam_limit_Nmm=.55,
             cam_inertia=145.,drive_duration=.35,ramp=.05,max_vel=34.,velocity_gain=44e3,position_gain=90.)
    return c

def clearance(c,q):
    """Distance from the nearest lobe to the infinite inclined wall. Positive is recessed."""
    return min(c['recess']+c['ecc']*math.cos(q+l['phase'])-l['radius'] for l in c['lobes'])

def envelope(c):
    x,_,z=c['axle']
    radius=c['ecc']+max(l['radius'] for l in c['lobes'])
    lateral=max(abs(l['ends'][k])+l['radius'] for l in c['lobes'] for k in (1,4))
    w=c['right'][0][0]
    values=dict(park_mm=clearance(c,0.),park_edge_mm=min(clearance(c,q) for q in [-.04,.04]),
        ceiling_mm=52.-z-radius,drum_mm=math.hypot(x,z)-22.-radius,guide_mm=c['lane']/2-lateral,
        far_wall_mm=w-x-radius,shaft_web_mm=c['lobes'][0]['radius']-c['ecc']-1.,
        max_normal_entry_mm=radius-c['recess'],zmin=z-radius,zmax=z+radius,
        axial_halfwidth_mm=lateral,sweep_radius_mm=radius)
    assert min(values.values())>.2,values
    assert values['zmin']>=37
    if len(c['lobes'])==2:
        values['axial_interlobe_mm']=c['lobes'][1]['ends'][1]-c['lobes'][0]['ends'][4]-2*c['lobes'][0]['radius']
        assert values['axial_interlobe_mm']>.2
    return values

class RotaryWheel(Wheel):
    def drive(self):
        super().drive()
        c=self.c
        assert self.g[-2].startswith('</body><body name="arm"')
        self.g[-2:]=['</body>']
        self.g.append(f'<body name="arm" pos="{vec(c["axle"])}" gravcomp="1"><joint type="hinge" axis="0 1 0"/>'
                      f'<inertial pos="0 0 0" mass="5" diaginertia="220 {c["cam_inertia"]} 220"/>')
        for i,l in enumerate(c['lobes']):
            self.g.append(f'<geom type="capsule" name="lobe{i}" fromto="{vec(l["ends"])}" size="{l["radius"]}"/>')
        # Keep the unused guide body for the original contact monitor's body indices.
        self.g.append('</body><body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/>'
                      '<inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body>')

class RotaryTrial(Guided):
    geometry=RotaryWheel
    def reset_cycle(self):
        super().reset_cycle()
        assert self.m.body('arm').id==2 and self.m.body('p0').id==4
        self.dwell0=None
        self.base=TAU*round(self.d.qpos[1]/TAU)
        self.park=None
        self.lock_failed=False
        self.cap_time=self.touch_ms=self.max_load=self.max_overlap=self.torque_peak=0.
        self.travel=self.max_speed=0.
        self.park_error=self.park_speed=self.recess=None

    def hold(self,goal,dur):
        if dur==self.cfg['dwell']:self.dwell0=self.d.time
        super().hold(goal,dur)

    def shake(self,goal):
        super().shake(goal)
        if self.dwell0 is None:return
        c=self.cfg
        t=self.d.time-self.dwell0
        span=c['drive_duration']; ramp=c['ramp']
        a=self.d.qpos[1]-self.base
        # Constant angular velocity between linear speed ramps.
        w=TAU/(span-ramp)
        if t<ramp: target,v=.5*w*t*t/ramp,w*t/ramp
        elif t<span-ramp:target,v=w*(t-.5*ramp),w
        elif t<span:
            rem=span-t
            target,v=TAU-.5*w*rem*rem/ramp,w*rem/ramp
        else:
            if self.park is None:self.park=0. if a<math.pi else TAU
            target,v=self.park,0.
        maxv=c['max_vel']
        req=max(-maxv,min(maxv,v+c['position_gain']*(target-a)))
        torque=c['velocity_gain']*(req-self.d.qvel[1])
        limit=c['cam_limit_Nmm']*1e6
        if abs(torque)>=limit:self.cap_time+=self.dt
        tau=max(-limit,min(limit,torque))
        self.d.qfrc_applied[1]=tau
        self.torque_peak=max(self.torque_peak,abs(tau)*1e-6)
        self.travel=max(self.travel,abs(a))
        self.max_speed=max(self.max_speed,abs(self.d.qvel[1]))

    def advance(self,goal,speed):
        torque=super().advance(goal,speed)
        if self.dwell0 is not None and self.steps%round(.001/self.dt)==0 and self.d.ncon:
            ct=self.d.contact
            mask=(self.m.geom_bodyid[ct.geom]==2).any(axis=1)
            if mask.any():
                adr=ct.efc_address[mask]
                assert min(adr)>=0
                load=float(self.d.efc_force[adr].sum())*1e-6
                self.max_load=max(self.max_load,load)
                self.max_overlap=max(self.max_overlap,-float(ct.dist[mask].min()))
                self.touch_ms+=load>.002
        return torque

    def radial(self):
        r=super().radial()
        if self.reached:
            a=self.d.qpos[1]-self.base
            self.park_error=abs(a-self.park)
            self.park_speed=abs(self.d.qvel[1])
            self.recess=clearance(self.cfg,a)
            self.lock_failed=self.park_error>.04 or self.park_speed>.6 or self.recess<=.2
        return r

    def extra(self):
        return dict(cam_contact_ms=int(self.touch_ms),cam_peak_N=round(self.max_load,5),
            cam_overlap_mm=round(self.max_overlap,6),cam_peak_Nmm=round(self.torque_peak,6),
            saturated_ms=round(1000*self.cap_time,4),max_angle_deg=round(math.degrees(self.travel),4),
            max_omega=round(self.max_speed,4),backout=int(self.park==0.),park_error_rad=self.park_error,
            park_speed=self.park_speed,park_recess_mm=self.recess,park_failed=int(self.lock_failed),
            pinch_source=self.mon.source)

def run(seeds):
    tag=datetime.now().strftime('%y%m%d_%H%M')
    folder=HERE/f'runs_{tag}'
    folder.mkdir()
    print(folder,flush=True)
    cases=[config(p,k) for p in FRESH for k in KEYS]
    spec=dict(configs=cases,seeds=seeds,turns=2,workers=4,pack_step=.00025,pack_mu=.3,
        engine=mj.__version__,python=sys.version.split()[0],numpy=np.__version__,
        bounds=[dict(name=c['name'],pill=c['pill'],**envelope(c)) for c in cases])
    (folder/f'config_{tag}.json').write_text(json.dumps(spec,indent=2))
    jobs=[(c,i,2,RotaryTrial) for i in seeds for c in cases]
    start=time.monotonic()
    import io
    stream=io.StringIO(newline='')
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i,seq in enumerate(pool.map(one,jobs),1):
            if i==1:
                writer=csv.DictWriter(stream,fieldnames=seq[0].keys())
                writer.writeheader()
            writer.writerows(seq)
            with (folder/f'partial_{tag}.jsonl').open('a') as file:
                file.write(json.dumps(seq)+'\n')
            if i%4==0:print(i,len(jobs),round(time.monotonic()-start,1),flush=True)
        output=folder/f'cycles_{tag}.csv'
        output.write_text(stream.getvalue())
        assert output.read_bytes()==stream.getvalue().encode()
        print('Saved',len(output.read_bytes()),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seeds',nargs='+',type=int,default=list(range(7101,7109)))
    run(ap.parse_args().seeds)
