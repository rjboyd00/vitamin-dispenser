"""Raise the rotating shelf. Compare with moving the two existing outboard clearance rays.
The replay set is a regression test, not an estimate of use probabilities.
"""
from pathlib import Path
import sys
OUT_J=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT_J.parent/'gentle_270101_1444'))
from curtain_270101_1458 import *
from functools import partial
BASE=16.103460535539504
BOTH=[1984,8178]
@dataclass(frozen=True)
class Rack(Inlet):
    optical:float=3.5
    height:float=22.35
def depth(name,z=BASE,x=3.50,h=22.35,mode=4):
    return Rack(name,crown=z-BASE,optical=x,height=h,parked=mode)
def build_optic():
    code=(folder/'observer_270101_1444.cpp').read_text()
    key='3.50*side+cfg[8],-15.1,22.35+cfg[9]'
    assert code.count(key)==2
    code=code.replace(key,'cfg[40]*side+cfg[8],-15.1,cfg[41]+cfg[9]')
    src=OUT_J/'rays_270101_1504.cpp'
    if not src.exists():
        with src.open('x')as f:f.write(code)
    assert src.read_text()==code
    import shutil
    dst=OUT_J/'exposure_270101_1444.hpp'
    if not dst.exists():shutil.copyfile(folder/dst.name,dst)
    assert dst.read_bytes()==(folder/dst.name).read_bytes()
    func=engine(src)
    func.argtypes=observe.argtypes
    return func
rays=build_optic()
class ShiftRays(Monitor):
    def settings(self,c):
        cfg=super().settings(c)
        assert len(cfg)==40
        return cfg+[self.profile.optical,self.profile.height]
    def solver(self,*args):
        return rays(*args,self.zone.ctypes.data,self.data.ctypes.data)
class Mark:
    """Independent geometry audit from poses at the command. Not accessible to a controller."""
    def trial(self):
        r=super().trial()
        x=self.arrays[0]
        j=r['turn']
        m=self.s.model;f=self.s.pocket[-1]
        item=dict(command_in='',second_height='',max_radius='',low_relative='',packing='',left_gap='',axis_error='',companion='',entry_first='',entry_next='',loaded_at_turn='',double_seated=False)
        if j>=0:
            q=x[:j+1,-self.s.n*7:].reshape(j+1,self.s.n,7)
            t=np.where(q[:,:,2]<22.,np.arange(j+1)[:,None],np.inf).min(0)
            t=np.sort(t[np.isfinite(t)])
            if len(t):item.update(entry_first=t[0]*.01)
            if len(t)>1:item.update(entry_next=t[1]*.01)
            angle=x[j,m.joint('drum').qposadr[0]]
            ca,sa=np.cos(angle),np.sin(angle)
            basis=np.array([[ca,0.,sa],[0.,1.,0.],[-sa,0.,ca]])
            loc=[]
            for idx,pose in enumerate(q[-1]):
                R=np.zeros(9);mj.mju_quat2Mat(R,pose[3:])
                centre=pose[:3]@basis
                v=(self.s.vs[idx]@R.reshape(3,3).T+pose[:3])@basis
                if -12.375<centre[1]<self.s.face and f-.10<=centre[2]<22.85:
                    axis=R.reshape(3,3).T@basis
                    loc.append((idx,centre,v,axis))
            item.update(command_in=len(loc),loaded_at_turn=','.join(str(k[0])for k in loc))
            if loc:
                item['max_radius']=max(np.hypot(v[:,0],v[:,2]).max() for _,p,v,R in loc)
                item['low_relative']=min(v[:,2].min()-f for _,p,v,R in loc)
                item['axis_error']=max(math.degrees(math.acos(min(1.,abs(R[2,1])))) for k,p,v,R in loc)
            if len(loc)>=2:
                p,q=loc[:2]
                item.update(second_height=max(p[1][2],q[1][2]),double_seated=True,
                  packing='stack'if abs(p[1][2]-q[1][2])>abs(p[1][0]-q[1][0])else 'edge_pair',
                  left_gap=abs(p[1][0]-q[1][0]),companion=abs(p[1][2]-q[1][2]))
        return dict(**r,**item)
class Check(Mark,Monitor):pass
class CheckRays(Mark,ShiftRays):pass
legacy=depth('base')
focus=depth('focus',BASE,1.65)
lowered=depth('low',BASE,1.65,22.18)
one=depth('G17',17.)
two=depth('G177',17.7)
high=depth('G182',18.2)
both=depth('G177focus',17.7,1.65)
options=[legacy,focus,lowered,depth('G165',16.5),one,two,high,both,depth('G177sweep',17.7,mode=0)]
def compare(job,profiles,off,face=ref,ctrl=guarded,body=Narrow,impl=None):
    out=[]
    for profile in profiles:
        use=CheckRays if getattr(profile,'optical',3.5)!=3.5 else Check
        solver=partial(impl or use,face=face)
        row,=try_all(job,[profile],{job[0]:body},off,ctrl,engine=solver)
        out.append(row)
    assert len(set(r['pose']for r in out))==1
    return out
def case_replay(row):
    job=(*key(row),float(row['us']),1)
    face=next(x for x in screen if x.name==row['face'])
    c=compare(job,options,173000000 if job[0]==8178 else 247000000,face)
    diff=[k for k,x in row.items()if k not in ('arm','toe','gap')and ('' if c[0][k] is None else str(c[0][k]))!=x]
    assert not diff,(row['seed'],diff)
    for t in c:t['archive']=row['face']
    return c
def doubles():
    a=[r for b in ('resized','pilot')for r in read(b)if int(r['lower'])>1]
    assert len(a)==7
    return a
def learn(job):return compare(job,options,413000000)
if __name__=='__main__':
    if 'replay'in sys.argv:
        run_batch(doubles(),OUT_J/'replay_270101_1504.csv.gz',case_replay,3)
    else:
        jobs=plans(BOTH,range(10))
        np.random.default_rng(6520).shuffle(jobs)
        run_batch(jobs,OUT_J/'learn_270101_1504.csv.gz',learn,5)
