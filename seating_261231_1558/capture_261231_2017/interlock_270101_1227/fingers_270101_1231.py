"""Lapped exit bridge. The last teeth pass on both sides of fixed V-shaped bridge supports."""
from interlock_270101_1229 import *
from spacer_270101_1212 import HARDWARE
import re
sys.path.insert(0,str(D.parent/'solver_270101_1226'))
from setback_270101_1231 import Setback
from guard_270101_1230 import Guard

class Bridge:
    cant=1.9
    spine=True
    tips=True
    def track(self):
        super().track()
        a,b=-27.15,-21.675
        if self.spine:
            self.static.append(self.hull([[x,y,z]for x in [-1.,1.]for y,h in [(a-1.8,25.35),(b,27.2)]for z in [23.40,h]]))
        if not self.tips:return
        for j,sg in enumerate([-1,1]):
            parts=[q for q in HARDWARE['stock_fork']if q['move']==j+1]
            pieces=self.mechanism[j]
            names=re.findall(r'<geom type="mesh" mesh="(m[0-9]+)"/>',pieces)
            assert len(names)==len(parts)
            for name,part in zip(names,parts):
                v=np.array(part['vertices'])
                if v[:,1].max()<=-29:
                    assert v[:,1].max()+2.7<a-.4
                    continue
                # Preserve moving tooth top on both sides of a longitudinal slot.
                assert np.allclose(np.unique(abs(v[:,0])),[1.4,5.03,9.45])
                y=np.unique(v[:,1]);assert len(y)==2
                h={t:v[(abs(v[:,0])==1.4)&(v[:,1]==t),2].max() for t in y}
                original=f'<geom type="mesh" mesh="{name}"/>'
                assert pieces.count(original)==1
                replacement=''
                for x1,x2,low in [(1.4,3.25,4.2),(7.1,9.45,4.2),(3.25,7.1,4.2)]:
                    vv=[[sg*x,u,z]for x in [x1,x2]for u in y for z in (low,19.5 if x1==3.25 else h[u]+min(x-1.4,3.63))]
                    replacement+=self.hull(vv)
                pieces=pieces.replace(original,replacement)
            self.mechanism[j]=pieces
            tip=[[sg*x,y,z]for x in [3.65,6.7]for y in (a,b)for z in [23.4,27.2+1.2*(x-1.8)+self.cant*(y-b)/(b-a)]]
            self.static.append(self.hull(tip))

class Spine(Bridge,Study):tips=False
class Comb(Bridge,Study):pass
class Low(Bridge,Study):cant=3.3
class Twin(Bridge,Study):spine=False
class Enclosed(Bridge,Guard):pass
class Back(Bridge,Setback):pass

def run_job(job,models,policies):
    out=[]
    i,l,r,us,stress=job
    for cls in models:
        s=cls(i,l,'shelf',us)
        study=Trial(s,i,l,r,us,stress)
        for c in policies:
            res=study.inspect(c)
            t,st,_,_=study.arrays
            collision='none'
            if res['unresolved']:
                inds=[int(g)for g in st[3:5]]
                bodies=[s.model.geom_bodyid[index] for index in inds]
                pill=next((k for k in bodies if k>=s.model.nbody-s.n),None)
                if pill is not None:
                    y=t[-1,-7*(s.model.nbody-pill)+1]
                    collision='rear' if y<-60 else 'handoff' if -32<y<-18 else 'other'
                else:collision='other'
            out.append(dict(hardware=cls.__name__,location=collision,**res))
    return out
def run_screen(job):return run_job(job,[Spine,Comb,Low,Twin],[legacy])
if __name__=='__main__':
    batch([(i,l,r,62.5,1)for i in (2074,9013)for l in ('pile','last2')for r in range(4,24)],'geometry_270101_1231.csv.gz',run_screen,3)
