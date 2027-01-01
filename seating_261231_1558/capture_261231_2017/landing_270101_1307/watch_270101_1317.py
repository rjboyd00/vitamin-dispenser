"""Test lower drum drive torque, a measured-angle cutoff, and the local lip relief. No automatic restart."""
from test_270101_1315 import *
sys.path.insert(0,str(here.parent/'lip_relief_270101_1314'))
from edge_270101_1316 import edge
@dataclass(frozen=True)
class Watch(Setting):
    torque:float=12.
    detect:bool=False
    trim:float=0.
class Cutout(Dual):
    solver=staticmethod(engine(here/'watch_270101_1316.cpp'))
    def __init__(self,*args):
        super().__init__(*args)
        rng=np.random.default_rng(self.key+319835)
        self.errors=np.r_[self.errors,np.radians((rng.normal(0,.1)+rng.normal(0,.15,512))*self.meta['stress'])]
        assert len(self.errors)==4096
    def settings(self,c):
        return super().settings(c)+[self.opt.torque,self.opt.detect]
    def trial(self):
        row=super().trial()
        x,st,ev,v=self.arrays
        end=math.degrees(x[-1,self.s.model.joint('drum').qposadr[0]])
        assert not v[75] or self.opt.detect
        return dict(**row,trip=bool(v[75]),cut_s=v[75]/100.,cut_deg=math.degrees(v[76]),angle_end=end,
             peak_N_rotor=v[77],rotor_overlap_mm=v[78],normal_integral_Ns=v[79],torque=self.opt.torque,
             trim=self.opt.trim,safe_check=bool(row['intact_check']and not v[75] and end>178))
zero=Watch('zeroed')
trim=Watch('lip',trim=.4)
lowdrive=Watch('limit',torque=2.0,detect=True)
safe=replace(lowdrive,name='trim_limit',trim=.4)
guard=replace(safe,name='trim_pause',after=14)
alarm=replace(zero,name='cut',detect=True)
def one(job,opts,models,offset):
    i=job[0];out=[]
    for o in opts:
        tr=make_trial(job,o,{i:edge(models[i],o.trim)},offset,Cutout)
        out.append(tr.trial())
    assert len({q['pose'] for q in out})==1
    return out
def challenge(job):
    models,_,offset=section(1 if job[0] in assignment else 2)
    return one(job,(zero,alarm,lowdrive,trim,safe,guard),models,offset)
if __name__=='__main__':
    bad=[(3635,'solo',2),(11611,'solo',1),(663,'pile',1),(6067,'solo',1),(1782,'pile',1),(4290,'solo',1)]
    jobs=[(*t,us,1)for us in (62.5,31.25)for t in bad]
    run_batch(jobs,'catch_270101_1317.csv.gz',challenge,3)

