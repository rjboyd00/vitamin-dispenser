"""Paired two-body gravity-feed diagnostic at the last opening, with an ideal interlock."""
import ctypes as ct,sys,math,time,csv,gzip,os
from pathlib import Path
from functools import lru_cache
import numpy as np
import mujoco as mj
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'library'))
from catalog_261231_1610 import Catalog
lib=Catalog(extended=True)
with gzip.open(HERE.parent/'inserts_261231_1653/pocket_assignments_261231_1731.csv.gz','rt')as stream:
    table=list(csv.DictReader(stream))
FIELDS='penetration_mm initial_mm blade_peak_N shoe_peak_N opposing_s before_mm rear_mm nose_mm retreat_mm seated clear armed released passage_s second retained frames clean'.split()
driver=ct.CDLL(str(HERE/'drive_261231_1737.dylib')).test
driver.argtypes=[ct.c_void_p]*3+[ct.c_int]+[ct.c_void_p]*4+[ct.c_int]
driver.restype=ct.c_int
def vec(a):return ' '.join('%.9g'%v for v in np.ravel(a))
def box(bounds,name=''):
    limits=np.array(bounds).reshape(3,2)
    assert (limits[:,1]>limits[:,0]).all()
    return f'<geom {name} type="box" pos="{vec(limits.mean(1))}" size="{vec(np.diff(limits)*.5)}"/>'
def actuator(joints,part,mass=10000):
    return f'<body gravcomp="1"><inertial pos="0 0 0" mass="{mass}" diaginertia="1000 1000 1000"/>'+joints+part+'</body>'
def axis(s,extra=''):return f'<joint axis="{s}" type="slide" {extra}/>'
class Cassette:
    def __init__(self,case,angle=30,grip=.83,dt=.00025,shoe=.38,shift=0,track=.23,damp=.335,thick=0):
        self.row=row=lib.cases[case]; self.id=row['id']
        info=table[self.id]
        assert int(info['row_id'])==self.id
        self.L,self.W,self.H=L,W,H=[float(info[f'd7_{k}_mm'])+shift for k in ('length','width','depth')]
        v=lib.vertices(self.id).astype('d')
        # Native coordinates are width, thickness, length. Use a proper rotation to place the longest along Y.
        order=['LWT'.index(c) for c in info['pill_axes_in_box_order']]
        p=[2,0,1];R=np.eye(3)[:,[p[order[j]]for j in [1,0,2]]]
        if np.linalg.det(R)<0:R[:,0]*=-1
        self.v=np.ascontiguousarray(v@R)
        self.v-=.5*(self.v.max(0)+self.v.min(0))
        if thick:self.v[:,2]*=1+thick/np.ptp(self.v[:,2])
        self.w,self.l,self.h=w,l,h=np.ptp(self.v,axis=0)
        self.dt=dt;self.case=case
        assert l<L and w<W and h<H and shoe<.55
        root=[box([-W/2,W/2,-3*L-6,0,-1,0]),box([-W/2,W/2,L,L+1,0,H+1]),box([-W/2,W/2,0,L,H,H+1])]
        for s in [-1,1]:
            x=s*(W/2+.5)
            root.append(box([x-.5,x+.5,-3*L-6,L+1,0,H+2]))
        # Sloped open feed, planar roof over the chamber. Support shoe is strictly upstream of the blade.
        pad=box([-.46*W,.46*W,-(.5+shoe/2)*l,-(.5-shoe/2)*l,h+.4,h+1.2],
            f'name="shoe" priority="2" friction="{grip} .003 .026"')
        assert -(.5-shoe/2)*l<-.6
        root.append(actuator(axis('0 1 0')+axis('0 0 1',f'limited="true" range="{-h*.60-.4} .6"'),pad,2))
        root.append(actuator(axis('0 0 1'),box([-.5*W,.5*W,-.6,0,H+.05,2*H+.60],'name="blade"')))
        root.append(actuator(axis('0 1 0'),box([-.5*W,.5*W,0,L,-1,0],'name="floor"')))
        for j in range(2):
            root.append(f'<body name="pill{j}" pos="0 0 {40+30*j}"><freejoint/><geom type="mesh" mesh="p" mass="{row["mass_g"]}" contype="1" conaffinity="3" priority="0" friction=".30 .003 .022"/></body>')
        g=math.radians(angle)
        self.xml=f"""<mujoco><compiler angle="radian" usethread="false"/>
          <option timestep="{dt}" gravity="0 {9810*math.sin(g)} {-9810*math.cos(g)}" integrator="implicitfast" solver="Newton" iterations="12" tolerance="1e-7" cone="elliptic" ccd_iterations="50" ccd_tolerance="0.00002" impratio="2"/>
          <default><geom contype="2" conaffinity="1" priority="1" condim="6" friction="{track} .003 .026" solref=".001 {damp}" solimp=".94 .99 .1"/></default>
          <asset><mesh name="p" vertex="{vec(self.v)}"/></asset><worldbody>{''.join(root)}</worldbody></mujoco>"""
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
    def pose(self,seed):
        rng=np.random.default_rng(seed)
        q=np.zeros((2,7));front=self.L-rng.uniform(.95,2.5)
        for j in range(2):
            yaw=rng.uniform(-1,1)*min(.055,.34*(self.W-self.w)/self.l)
            c,s=math.cos(yaw),math.sin(yaw)
            x,y=self.v[:,0]*c-self.v[:,1]*s,self.v[:,0]*s+self.v[:,1]*c
            q[j,0]=-.5*(x.min()+x.max())+rng.uniform(-.32,.32)*(self.W-np.ptp(x))
            q[j,1]=front-y.max()
            front=q[j,1]+y.min()-rng.uniform(.10,.70)
            q[j,2]=self.h*.5+rng.uniform(.04,.18)
            q[j,3:]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]
        return q
    def run(self,seed,stroke,load=.10,t0=.080,hold=.030,draw=.060,record=False):
        pose=self.pose(seed)
        setup=np.array([self.L,self.W,self.H,max(stroke,0),load if stroke>=0 else 0,t0,hold,draw],dtype=float)
        out=np.zeros(18)
        stride=max(1,round(.005/self.dt))
        trace=np.empty((math.ceil((t0+hold+draw+.30)/(self.dt*stride))+3,19))if record else None
        rc=driver(self.model._address,self.data._address,self.v.ctypes.data,len(self.v),setup.ctypes.data,pose.ctypes.data,out.ctypes.data,trace.ctypes.data if record else None,stride)
        return dict(code=rc,**dict(zip(FIELDS,out))),trace[:int(out[16])] if record else None
if __name__=='__main__':
    for k in (131,6020,4,134,2074,473,3661,12519,44,188,4006,10453):
        a=Cassette(k);start=time.time()
        for i in range(2):
            for move in [-1,0,1,2,3]:
                r,t=a.run(81233+i,move,record=True)
                if not i:print(k,move,*[round(float(r[k]),3)for k in ('code','penetration_mm','before_mm','nose_mm','retreat_mm','seated','armed','passage_s','clean')])
        print('ms per',round(100*(time.time()-start),2))
