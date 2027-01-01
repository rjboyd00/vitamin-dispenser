"""Matched entrance and staircase profiles for the guarded three-insert feeder."""
from pathlib import Path
import sys,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'landing_270101_1307'))
from permit_270101_1319 import *
from fixture_261231_1615 import vec
from results_270101_1320 import group,totals,diff
from dataclasses import dataclass,replace
@dataclass(frozen=True)
class Shape:
    name:str
    slope:float=1.
    last:float=0.
    rim:float=1.8
    bias:float=0.
    finish:float=0.
    lift:float=0.
    bank:float=1.2
    twist:float=0.
    stepbias:float=0.
    shelf:float=0.
    lip:float=0.
    def path(self,y,side):
        return self.rim+self.bias*side+(y+21.675)/9*(self.finish+side*self.twist)
    def tooth(self,v,sign):
        end=np.max(v[:,1])
        if end<self.last:return v
        top=v[:,2]>20
        assert np.all(np.abs(v[:,0])>=1.4-1e-6)and np.any(top)
        x=np.abs(v[top,0])
        dz=(self.slope-1.)*np.minimum(3.63,x-1.4)+self.lift+self.stepbias*sign
        v[top,2]+=dz
        return v
    def apply(self,s):
        if self.last<0:
            for j,sign in enumerate((-1,1)):
                for token in re.findall(r'mesh="m([0-9]+)"',s.mechanism[j]):
                    i=int(token)
                    if i in (84,87,93,97,100):continue
                    item=ET.fromstring(s.assets[i])
                    v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
                    assert sign*np.mean(v[:,0])>0
                    if v[:,2].max()<20:continue
                    item.set('vertex',vec(self.tooth(v,sign)))
                    s.assets[i]=ET.tostring(item,encoding='unicode')
        if (self.rim,self.bias,self.finish,self.bank,self.twist)!=(1.8,0.,0.,1.2,0.):
            for j,sign in enumerate((-1,1)):
                assert f'mesh="m{3+j}"'in s.static[23+j]
                v=[]
                for y,h in [(-21.675,27.2),(-12.675,24.)]:
                    w=self.path(y,sign);assert .2<=w<=5.
                    v.extend([[sign*x,y,z]for x,z in [(w,h),(16,h),(16,h+self.bank*(16-w))]])
                s.static[23+j]=s.hull(v)
                if self.lip:
                    w=self.path(-21.675,sign)
                    s.static[110+j]=s.hull([[sign*x,y,z]for x in (3.65,6.7)for y in (-27.15,-21.675)
                        for z in (23.4,27.2+self.bank*(x-w)+1.9*(y+21.675)/5.475)])
@lru_cache(None)
def shaped(cls,o):
    if o.name=='stock':return cls
    class Cut(cls):
        def track(self):
            super().track()
            o.apply(self)
    Cut.__name__=cls.__name__+o.name
    return Cut
def restricted(models,cls=Narrow):return {i:c for i,c in models.items()if c is cls}
C=new_panel();D4=untouched()
def simulate(job,settings,models=C,offset=121000000,control=guarded,engine=Local):
    i=job[0];out=[]
    for o in settings:
        t=make_trial(job,replace(control,name=o.name),{i:shaped(models[i],o)},offset,engine)
        r=t.trial()
        r.update(high_roll=bool(r['counted_one']and r['shape']in ('caplet','oval')and float(r['tilt'])>75),
                 flat_exit=bool(r['counted_one']and r['shape']in ('caplet','oval')and float(r['tilt'])<10))
        out.append(r)
    assert len({q['pose']for q in out})==1
    return out
def batch_run(jobs,name,work,workers=6):
    run_batch(jobs,root/name,work,workers)
stock_shape=Shape('stock')
broad=Shape('broad',rim=3.05)
entry=Shape('choke',rim=3.05,finish=-1.25)
tilted=Shape('offset',rim=2.5,bias=.95)
flat=Shape('low',last=-71.,slope=.28,lift=.55)
head=replace(flat,name='front',last=-41.)
tip=Shape('tip',last=-41.,slope=.05,lift=.45,rim=2.95,lip=1)
mix=replace(flat,name='comb',rim=2.95,lip=1)
tests=[stock_shape,broad,entry,tilted,replace(tilted,name='twist',twist=-1.9),
       Shape('bank',bank=.55),flat,head,tip,mix,replace(flat,name='unequal',stepbias=.60),
       Shape('level',last=-71.,slope=.58,lift=.15,rim=2.5,lip=1)]
if __name__=='__main__':
    batch_run(plans(restricted(C),[0]),'step_270101_1328.csv.gz',partial(simulate,settings=tests))

