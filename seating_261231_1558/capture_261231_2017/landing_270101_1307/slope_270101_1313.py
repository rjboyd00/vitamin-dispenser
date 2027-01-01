"""Screen gravity, stair speed, and a simulated independent jaw reference, with the same three inserts."""
from stop_270101_1312 import *
sys.path.insert(0,str(here.parent/'seat_audit_270101_1306'))
from session_270101_1312 import audit_session
@dataclass(frozen=True)
class Setting(Detail):
    mode:int=0
    reference:bool=True
    slope:float=0.
    hz:float=18.
    after:int=0
    coast:float=.07
    def control(self):return replace(super().control(),coast=self.coast)
class Motor:
    def __init__(self,base,hz):self.base=base;self.hz=hz
    def drive(self):
        params=self.base.drive()
        params[1]=self.hz
        return params
    def __getattr__(self,k):return getattr(self.base,k)
class Run(ControlSession):
    def __init__(self,*args):
        super().__init__(*args)
        o=self.opt
        if o.slope:
            angle=math.radians(o.slope)
            self.s.model.opt.gravity[:]=[0.,9810*math.sin(angle),-9810*math.cos(angle)]
        self.base=Motor(self.base,o.hz)
        assert not o.zero
        self.cal=np.zeros(2)
        if o.reference:
            rng=np.random.default_rng(913093+self.key)
            ref=self.bias+rng.normal(size=(12,2))*.015*self.meta['stress']
            self.cal=ref.mean(axis=0)+rng.normal(size=2)*.010*self.meta['stress']
            self.errors[:1604].reshape(-1,4)[:,:2]-=self.cal
    def trial(self):
        row=super().trial()
        info=audit_session(self,row)
        out={k:info.get(k,'')for k in ['diagnosis','angle','tilt','yaw','rim','movement','follower_clear',
                            'snapshot_fixed_mm','snapshot_jaw_mm','snapshot_other_pill_mm']}
        hazard=any((out[k] or 0)>0 for k in out if k.startswith('snapshot'))
        return dict(**row,**out,contact_45=hazard,cal_l=self.cal[0],cal_r=self.cal[1],
          clean_cross=bool(row['no_warning_one']and not row['below_stairs']and not hazard and out['follower_clear']))
def make_trial(job,o,models=assignment,offset=90000000,trial=Run):
    i,l,r,us,stress=job
    s=fixture(i,l,r,us,rig2(models[i],o))
    return trial(s,*job,offset,o)
def matched(job,opts,models=assignment,offset=90000000,trial=Run):
    rows=[make_trial(job,o,models,offset,trial).trial() for o in opts]
    assert len({r['pose'] for r in rows})==1
    return rows
stock=Setting('reference',reference=False)
ref=Setting('zeroed')
couple=Setting('zeroed_deck',jaw='flat',mode=1,opening=5,rest=19)
angles=[stock,ref]+[replace(ref,name='gravity'+str(deg),slope=deg) for deg in (-5,5,10,15,20)]+[
    replace(ref,name='hz'+str(hz),hz=hz)for hz in (12,15,21)]+[couple,replace(couple,name='gravity_deck',slope=10.)]
if __name__=='__main__':
    run_batch(plans(assignment,[0]),'slope_270101_1313.csv.gz',partial(matched,opts=angles),6)

