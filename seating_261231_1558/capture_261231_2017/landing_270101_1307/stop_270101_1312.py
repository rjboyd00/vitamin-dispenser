"""Matched pilot. Sliding fork faces, upstream restriction, and spring follower."""
from platform_270101_1309 import *
from fixture_261231_1615 import moving,axis
@dataclass(frozen=True)
class Detail(Design):
    flare:bool=False
    stop:int=0
    delay:float=0.
    force:float=.060
    setback:float=-6.
    zero:bool=False
    groove:float=0.
class Throat(Landing):
    def track(self):
        super().track()
        opt=self.setting
        if opt.flare:
            for j,sign in enumerate((-1,1)):
                assert f'mesh="m{3+j}"' in self.static[23+j]
                self.static[23+j]=self.hull([[sign*x,y,z] for y,h,w in [(-21.675,27.2,1.8),(-12.675,24.,4.875)]
                    for x,z in [(w,h),(16,h),(16,h+1.2*(16-w))]])
        if opt.roof:
            z=24.+lib.cases[self.target]['thickness_mm']+opt.roof
            self.static[-1]=box((0.,(self.face+opt.setback)/2,z+1.),(4.5,(self.face-opt.setback)/2,1.))
        if opt.groove:
            length,outer,floor=self.pocket
            mid=outer*.60
            fins=''.join(self.hull([[s*x,y,z]for y in (-12.20,self.face)for x,z in [(mid,floor),(outer,floor),(outer,floor+opt.groove)]])for s in (-1,1))
            k,=[k for k,g in enumerate(self.mechanism)if 'name="drum"'in g]
            self.mechanism[k]=self.mechanism[k].replace('</body>',fins+'</body>')
        if opt.stop:
            assert 'mesh="m70"' in self.static[84]
            def panel(xs,ys):return self.hull([[x,y,z]for x in xs for y in ys for z in (41.7272-.22*(y+12.675),88.)])
            self.static[84]=''.join(panel(*q) for q in [((-16,-4.45),(-21.675,-12.675)),((4.45,16),(-21.675,-12.675)),
                ((-4.45,4.45),(-21.675,-16.25)),((-4.45,4.45),(-13.35,-12.675))])
            tip=box((0,-14.4,26.925),(1.40,.7,1.575))
            stem=box((0,-14.8,61.75),(4.20,1.2,33.25))
            self.mechanism.append(moving(axis('stop',(0,0,1)),[tip,stem],mass=1.5,iner=900.))
@lru_cache(maxsize=None)
def rig2(cls,opt):return type(cls.__name__+opt.name,(Throat,cls),dict(setting=opt))
class ControlSession(Session):
    solver=staticmethod(engine(here/'stop_270101_1310.cpp'))
    def __init__(self,*a):
        super().__init__(*a)
        rng=np.random.default_rng(self.key+671730)
        self.errors=np.r_[self.errors,(rng.normal(0,.045)+rng.normal(0,.015,512))*a[5]]
        if self.opt.zero:
            assert self.opt.mode in (1,3)
            reads=self.errors[:2048].reshape(-1,4)
            home=reads[1:13,:2].mean(axis=0)
            reads[13:,:2]-=home
    def settings(self,c):
        return super().settings(c)+[self.opt.delay,self.opt.force,self.opt.stop==1]
    def trial(self):
        row=super().trial()
        x,st,ev,status=self.arrays
        if self.opt.zero:
            assert np.max(abs(ev[1:13,1]-3.30))<.001
        if status[70]:assert row['turn']<0
        return dict(**row,blocked=bool(status[70]),pos_at_drop=status[69],peak_N=status[66],
            gate_miss=bool(status[71]or (row['turn']>=0 and status[72]>.50)))
control=Detail('flat','flat')
home=replace(control,name='home',zero=True)
latehome=replace(home,name='later',beam=-4.45)
spread=replace(latehome,name='spread',flare=True)
low=replace(spread,name='short_roof',roof=1.2)
vfloor=replace(home,name='guide',groove=.42)
timed=replace(home,name='timed',rest=19,opening=5)
finger=replace(timed,name='finger',stop=1)
further=replace(finger,name='deep',beam=-4.45)
loose=replace(further,name='unverified',stop=2)
variants=(control,home,latehome,spread,low,vfloor,timed,finger,further,loose)
def session(job,o,models=assignment,offset=90000000):
    i,l,r,us,stress=job
    s=fixture(i,l,r,us,rig2(models[i],o))
    return ControlSession(s,*job,offset,o)
def compare(job,opts=variants,models=assignment,offset=90000000):
    rows=[session(job,o,models,offset).trial()for o in opts]
    assert len({r['pose'] for r in rows})==1
    return rows
if __name__=='__main__':
    run_batch(plans(assignment,[0]),'stop_270101_1312.csv.gz',compare,6)

