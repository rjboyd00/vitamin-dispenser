"""3D rigid mesh feeding tests. Units are mm, g and seconds. Fittings use the actual collision parts."""
from pathlib import Path
from dataclasses import dataclass
import os,sys,ctypes as ct,json,math,time
import numpy as np
import mujoco as mj
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'library'))
from cartridge_261231_1620 import cartridge, parts
from catalog_261231_1610 import Catalog
HARDWARE=json.loads((HERE/'hardware_261231_1614.json').read_text())
HOP=['wing','funnel','channels','together','alternate','rotate','brush']
STEP=['stock','pitch3','pitch5','aligned','half','reverse','together','circle','slow','fast']
ENDS=['stock','ease','dip','crest']
GATES=['bare','rigid','spring']
LOADS=['solo','last2','pile','mixed']
DRIVER=ct.CDLL(str(HERE.parent/'build'/'flow_261231_1612.dylib'))
run=DRIVER.simulate
run.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_int,ct.c_double,ct.c_int]+[ct.c_double]*5+[ct.c_void_p]*2
run.restype=ct.c_int

def vec(v):return ' '.join(f'{x:.9g}' for x in np.ravel(v))
def box(c,h,rotation=0):
    return f'<geom type="box" pos="{vec(c)}" size="{vec(h)}" euler="0 0 {rotation}"/>'

def axis(name,direction,rot=False,extra=''):
    return f'<joint name="{name}" type="{"hinge" if rot else "slide"}" axis="{vec(direction)}" {extra}/>'
def moving(joints,parts,c=(0,0,0),mass=10000,iner=1e6):
    return (f'<body gravcomp="1" pos="{vec(c)}"><inertial pos="0 0 0" mass="{mass}" diaginertia="{iner} {iner} {iner}"/>'
        +joints+''.join(parts)+'</body>')

@dataclass(frozen=True)
class Design:
    module:str
    hopper:str='alternate'
    stair:str='stock'
    end:str='stock'
    gate:str='bare'
    @property
    def name(self):
        if self.module=='hopper':return 'hopper_'+self.hopper
        if self.module=='stairs':return 'stairs_'+self.stair
        if self.module=='drum':return 'drum_'+self.end+'_'+self.gate
        return 'line_'+self.hopper+'_'+self.stair+'_'+self.end+'_'+self.gate
    def drive(self):
        s=self.stair
        hz={'slow':12,'fast':21,'circle':14}.get(s,18)
        return [HOP.index(self.hopper) if self.module in ('hopper','line') else -1,hz,
            1 if s=='together' else -1,0 if s=='circle' else 115,2.3 if s=='circle' else 2.7,
            2.3 if s=='circle' else 1.25,{'hopper':.34,'stairs':.34,'drum':1.08,'line':1.60}[self.module],.66]
    def length(self):return dict(hopper=1.08,stairs=1.12,drum=2.14,line=2.66)[self.module]
class Scene:
    def __init__(self,design,models,catalog,dt=.00025):
        self.design=design;self.cases=models;self.catalog=catalog
        self.vs=[np.ascontiguousarray(catalog.vertices(c['id']),dtype=float) for c in models]
        self.n=len(models);self.dt=dt
        self.assets=[];self.static=[];self.mechanism=[];self.pills=[]
        if design.module in ('hopper','line'):self.hopper()
        if design.module!='hopper':self.track()
        maps={}
        for j,(r,v) in enumerate(zip(models,self.vs)):
            if r['id'] not in maps:maps[r['id']]=self.mesh(v)
            name=maps[r['id']]
            self.pills.append(f'<body name="p{j}" pos="0 0 {60+34*j}"><freejoint/><geom name="geom{j}" type="mesh" mesh="{name}" mass="{r["mass_g"]}" contype="1" conaffinity="3" priority="0" friction=".30 .003 .022"/></body>')
        body=''.join(self.static+self.mechanism+self.pills)
        self.xml=f'''<mujoco><compiler angle="radian" inertiafromgeom="auto" usethread="false"/>
        <option timestep="{dt}" gravity="0 0 -9810" integrator="implicitfast" solver="Newton" iterations="12" tolerance="1e-7" cone="elliptic" ccd_iterations="50" ccd_tolerance="0.00002" impratio="2"/>
        <default><geom contype="2" conaffinity="1" priority="1" condim="6" friction=".23 .003 .026" solref=".001 .335" solimp=".94 .99 .1"/></default>
        <asset>{''.join(self.assets)}</asset><worldbody>{body}</worldbody></mujoco>'''
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
        self.radii=np.array([np.linalg.norm(p,axis=1).max() for p in self.vs])
    def mesh(self,v):
        name=f'm{len(self.assets)}'
        self.assets.append(f'<mesh name="{name}" vertex="{vec(v)}"/>')
        return name
    def hull(self,v):return f'<geom type="mesh" mesh="{self.mesh(v)}"/>'
    def hopper(self):
        kind=self.design.hopper
        # Same inner radius across all treatments. Two wings fit inside the stationary shell.
        y0=-56.6;z0=45.
        n=16
        for k in range(n):
            a=2*math.pi*k/n
            self.static.append(box((17.2*math.cos(a),y0+17.2*math.sin(a),z0+110),(1,3.46,113),a))
        self.static.append(box((0,y0,z0+221),(22,22,1)))
        def slab(angle,half,rise):
            a=np.r_[math.acos(half/15.7),np.linspace(math.acos(half/15.7),-math.acos(half/15.7),13)[1:]]
            return [[15.7*math.cos(b+angle),15.7*math.sin(b+angle),z]for b in a for z in [0,3+rise*(15.7*math.cos(b)-half)]]
        deck=[]
        for j,ang in enumerate([0,math.pi]):
            wing=[self.hull(slab(ang,6,.67))]
            if kind=='channels':
                # Raised ridges parallel to the slot. The downstream end is beveled away.
                for x in [8.5,12.]:
                    height=3+.67*(x-6)
                    wing.append(self.hull([[(-1)**j*(x+dx),y,height+dz]for y in [-9.0,9.0] for dx,dz in [(-.7,-.47),(0,1.55),(.7,.47)]]))
            if kind in ['together','alternate']:
                self.mechanism.append(moving(axis(['hr','hl'][j],(0,0,1)),wing,(0,y0,z0)))
            else:deck.extend(wing)
        if kind=='funnel':
            for ang in [math.pi/2,-math.pi/2]:deck.append(self.hull(slab(ang,11.5,1.34)))
        if kind=='rotate':self.mechanism.append(moving(axis('rot',(0,0,1),True),deck,(0,y0,z0)))
        elif deck:self.static.append(f'<body pos="0 {y0} {z0}">'+''.join(deck)+'</body>')
        if kind=='brush':
            # Hinged compliant comb. One torsion spring represents the tuft, no individual fibers.
            rods=[f'<geom type="capsule" size=".75" fromto="{x} 0 18 {x} 0 10.2"/>' for x in (3,6,9,12)]
            rake=moving(axis('brush',(0,0,1),True,'stiffness="12000" damping="400"'),
                       rods+[box((7.5,0,18),(5.25,1.,.8))],mass=.4,iner=31)
            self.mechanism.append(moving(axis('rot',(0,0,1),True),[rake],(0,y0,z0)))
    def track(self):
        d=self.design
        end=d.end+('_fork' if d.gate!='bare' else '')
        self.pocket=(24.75,4.8,12.95)
        if d.end=='matched':
            assert d.gate=='bare'
            self.pocket=cartridge(self.cases[0])
            base=list(parts(self.cases[0],HARDWARE['stock']))
        else:base=HARDWARE[end]
        if d.stair in HARDWARE and d.stair!='stock':
            base=[o for o in base if o['move'] not in [1,2]]+[o for o in HARDWARE[d.stair] if o['move'] in [1,2]]
        groups={k:[]for k in [1,2,5,6,7]}
        for o in base:
            i=o['id'];v=np.array(o['vertices'])
            if d.module=='stairs' and (i not in [54,59,60,61,62,63,64,68,94]):continue
            if i==120:continue  # open detector, no floor impacts
            g=7 if o['rotor'] else o['move']
            if i in [125,129]:
                item=f'<geom type="cylinder" pos="0 {v[:,1].mean()} 0" size="22 1.2125" euler="1.5707963268 0 0"/>'
            elif len(v)==8 and all(len(np.unique(p))==2 for p in v.T):
                item=box((v.min(0)+v.max(0))/2,np.ptp(v,axis=0)/2)
            else:item=self.hull(v)
            if g:groups[g].append(item)
            else:self.static.append(item)
        for g,label in [(1,'l'),(2,'r')]:
            self.mechanism.append(moving(axis(label+'y',(0,1,0))+axis(label+'z',(0,0,1)),groups[g]))
        if groups[7]:
            self.mechanism.append(moving(axis('drum',(0,1,0),True),groups[7],mass=40,iner=11500))
        if groups[5]:
            for g,label,s in [(5,'gl',1),(6,'gr',-1)]:
                self.mechanism.append(moving(axis(label,(s,0,0)),groups[g],mass=2.5 if d.gate=='spring' else 10000))
    def launch(self,seed,load):
        # Uniform azimuth. Start from rest with independent rolls. A mixed obstruction starts crosswise.
        rng=np.random.default_rng(seed)
        n=self.n;r=self.radii
        q=np.zeros((n,7))
        phase=rng.uniform(-math.pi,math.pi,n)
        roll=rng.uniform(-math.pi,math.pi,n)
        if load=='mixed':phase[0]=math.pi/2+rng.uniform(-.13,.13)
        if self.design.module!='hopper' and self.design.module!='line':
            y=-56.6;z=38
            if self.design.module=='drum':
                phase*=.22;roll*=.18
                y=-41.0-r
                if load=='mixed':phase[0]=math.pi*.32+rng.uniform(-.1,.1)
        else:y=-56.6;z=67
        shift=np.minimum(1.,np.maximum(0.,15.55-r))
        q[:,0]=shift*rng.uniform(-.6,.6,n)
        q[:,1]=y+shift*rng.uniform(-.6,.6,n)
        q[:,2]=z+np.cumsum(2*r+1)-r
        # Local X stays transverse, Y maps to vertical, Z maps to feed. Then roll and yaw.
        ca,sa=np.cos(phase/2),np.sin(phase/2)
        cr,sr=np.cos(roll/2),np.sin(roll/2)
        q[:,3:]=np.stack([ca*cr-sa*sr,-ca*cr-sa*sr,ca*sr-sa*cr,ca*sr+sa*cr],axis=1)/math.sqrt(2)
        return q
    def motion(self,seed,load,stride=None):
        m,d=self.model,self.data
        mj.mj_resetData(m,d)
        q0=self.launch(seed,load)
        d.qpos[-self.n*7:]=q0.reshape(-1)
        steps=round(self.design.length()/self.dt)
        stride=stride or round(.01/self.dt)
        rec=np.empty((1+steps//stride,m.nq),float);stats=np.zeros(10+2*self.n)
        code=run(m._address,d._address,self.n,steps,stride,*self.design.drive(),rec.ctypes.data,stats.ctypes.data)
        if code!=len(rec):return code,rec[:int(stats[-1])],stats
        return 0,rec,stats
