"""Larger, reversible saws. Use the actual fraction of each tooth at both ends of the row."""
from compare_261231_1437 import *
from channel_261230_1533 import piece
from dataclasses import replace
from functools import lru_cache
from itertools import product
import hashlib

# These profiles are concave so that each tooth is exactly one convex collision component.
PROFILES={'saw':[(0,.5),(1,-.5)],'reverse':[(0,-.5),(1,.5)],
  'tent':[(0,-.5),(.50,.5),(1,-.5)],'early':[(0,-.5),(.17,.5),(1,-.5)],
  'late':[(0,-.5),(.83,.5),(1,-.5)],'crown':[(0,-.5),(.20,.25),(.5,.5),(.80,.25),(1,-.5)],
  'mesa':[(0,-.5),(.18,.5),(.54,.5),(1,-.5)]}
@dataclass(frozen=True)
class Saw:
    n:int=5
    profile:str='saw'
    height:float=2.7
    frac:float=.5
    gap:float=2.8
    bank:float=1.
    hz:int=18
    beta:int=115
    phase:int=-1
    dy:float=2.7
    dz:float=1.25
    @property
    def tag(self):
        return f'saw_{self.n}_{self.profile}_{round(self.height*10)}_o{round(100*self.frac)}_g{round(10*self.gap)}_v{round(100*self.bank)}_{self.hz}hz_b{self.beta}_p{self.phase}_y{round(self.dy*100)}z{round(self.dz*100)}'
    def form(self,arm):
        c=cases[arm]
        out=[]
        pitch=RUN/self.n
        left=-70.15
        right=left+RUN
        poly=PROFILES[self.profile]
        xx,yy=np.array(poly).T
        assert np.all(np.diff(np.diff(yy)/np.diff(xx))<=1e-9)
        for k,sgn in [(1,-1),(2,1)]:
            shift=self.frac if k==2 else 0.
            for i in range(self.n+1):
                l=left+(i-shift)*pitch
                a=max(left,l);b=min(right,l+pitch)
                if b-a<1e-6:continue
                nodes=[a]+[l+u*pitch for u,v in poly if a+1e-7<l+u*pitch<b-1e-7]+[b]
                verts=[]
                for x in (self.gap/2,5.03,9.45):
                    for y in nodes:
                        z=27.48-c.rise*(right-y)/RUN+self.bank*(min(x,5.03)-self.gap/2)
                        top=z+self.height*np.interp((y-l)/pitch,xx,yy)
                        assert top>4.2 and top+self.dz<44
                        if y==a or y==b:verts.append([x*sgn,y,4.2])
                        verts.append([x*sgn,y,top])
                out.append(piece(59+k,'capped_v',verts,k))
        return out
SAWS={}
def register(s):
    name=s.tag
    if name in SAWS:
        assert SAWS[name]==s
        return name
    p=Pulse(True,True)
    add(name,STAGES[SLIM],phase=s.phase,lift=p.gain/100,push=-p.trigger,delay=1000+s.beta,
        hz=s.hz,ry=s.dy,rz=s.dz,teeth=s.n,relief=s.height,stagger=s.frac,gap=-s.gap,bank=s.bank)
    settings[name]=p
    cores[name]=name+'_rail'
    cases[cores[name]]=replace(cases[name],lift=0,push=0)
    SAWS[name]=s
    return name
original=rails.reshape
def new_mesh(name,drum,parts):
    out=original(name,drum,parts)
    if name not in SAWS:return out
    s=SAWS[name]
    if s.profile=='saw':return out
    # Keep the wall order, shared base, hood, and stationary outer ledges.
    teeth=iter(s.form(name))
    changed=[next(teeth) if o['role']=='capped_v' else o for o in out]
    assert next(teeth,None) is None
    return changed
rails.reshape=new_mesh
def catalog():
    tests=[]
    for n,h,profile in product([2,3,4,5,6,8],[2.7,4.5,6.],PROFILES):
        tests.append(Saw(n,profile,h))
    for n,h in product([2,3,4],[7.2]):
        for profile in ['saw','reverse','tent','crown']:tests.append(Saw(n,profile,h))
    for n,rate,mode in product((2,3,5),(9,12,15,18,21),[(115,-1,2.7,1.25),(115,1,2.7,1.25),(115,90,2.7,1.25),(0,-1,2.3,2.3),(60,-1,2.7,1.25),(90,-1,2.7,1.25)]):
        beta,phase,dy,dz=mode
        tests.append(Saw(n,height=4.5 if n<4 else 2.7,hz=rate,beta=beta,phase=phase,dy=dy,dz=dz))
    for n,g,v in product((2,3,5),(1.8,2.8,4.4,5.6),(.6,1.,1.4)):
        tests.append(Saw(n,height=4.5 if n<4 else 2.7,gap=g,bank=v))
    for n,frac in product((2,3,4,5,6,8),(0,.25,.5,.75)):
        tests.append(Saw(n,height=4.5 if n<5 else 2.7,frac=frac))
    # Add matched slope reversals for *every* one-directional saw.
    tests.extend([replace(s,profile='reverse') for s in tests if s.profile=='saw'])
    return list(dict.fromkeys(register(s) for s in tests))
DESIGNS_X=catalog()
def poses():
    data=singles(POSES)
    for p in data:
        p['q'][0][2]=40.4
        p['signature']=hashlib.sha256((p['pill']+str(p['q'][0])).encode()).hexdigest()
    return data
SINGLE_X=poses()
# Four poses of three evenly spaced size classes for screening. No synthetic weighting.
SUBSET=[p for p in SINGLE_X if p['pill'] in ('BI1','size00','BE1')]
MATCHED=json.loads((ROOT/'input/matched_piles_261231_1445.json').read_text())['packs']
def check(n):
    s=SAWS[n]
    out=shape(n,'H24')
    assert [k['move'] for k in out if k['id']>=130]==[3,4]
    for m in (1,2):
        teeth=[np.array(u['vertices']) for u in out if u['move']==m]
        assert len(teeth)==s.n+(m==2 and s.frac>0)
        assert np.isclose(min(abs(t[:,0]).min() for t in teeth),s.gap/2)
        assert np.isclose(sum(np.ptp(t[:,1]) for t in teeth),RUN)
        assert min(v[:,2].min() for v in teeth)-s.dz>=1.2
        assert min(v[:,1].min() for v in teeth)-s.dy>=-73.
        assert max(v[:,1].max() for v in teeth)+s.dy<=-21.875
        assert max(v[:,2].max() for v in teeth)+s.dz<44
    assert max(2/s.hz,.25)<=.28
if __name__=='__main__':
    print('Geometries',len(DESIGNS_X),'launches',len(SUBSET),len(MATCHED),flush=True)
    for n in DESIGNS_X:check(n)
    print('Geometry checks complete',flush=True)
    if 'run' in sys.argv:
        batch('shapes',jobs(DESIGNS_X,SUBSET,OFF,25,1),workers=6)
        assert len(runs('shapes'))==len(DESIGNS_X)*len(SUBSET)
