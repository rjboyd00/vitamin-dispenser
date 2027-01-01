"""Flat forks with broader support at rest, translating outward for the transfer."""
from repeat_270101_1416 import *
@dataclass(frozen=True)
class Doors(Inlet):
    parked:int=1
    travel:float=4.75
    hold:int=19
    release:int=5
    opened:int=12
    spot:float=-10.
    jaw:str='flat'
class Support(Shift):
    solver=staticmethod(engine(root/'split_270101_1436.cpp'))
    def settings(self,c):
        v=super().settings(c)
        if self.profile.travel!=3.4:v[10]=self.profile.travel-.10
        return v+[self.profile.travel]
    def trial(self):
        r=super().trial()
        h=self.profile.travel
        gap=10.1-2*h
        q,st,ev,v=self.arrays
        true_bad=r['turn']>=0 and float(r['gap_turn'])>=gap+.2-1e-9
        assert abs(ev[1,1]-gap)<.001
        passed=r['safe_check']and not true_bad and not r['no_cross_turn']and not r['triggered_empty']
        return dict(**r,closed_gap=gap,undertravel=bool(true_bad),checked=bool(passed))
pair0=Doors('original',travel=3.40)
split=Doors('split')
experiments=(pair0,split,replace(split,name='gap14',travel=4.35),replace(split,name='gap22',travel=3.95),
       replace(split,name='fast',release=3),replace(split,name='slow',release=12),
       replace(split,name='high',spot=-6.75),replace(split,name='now',hold=6),
       replace(split,name='confirm',parked=3),replace(split,name='bevel',jaw='bevel'))
def platform_test(job,settings=experiments,models=C,offset=121000000):
    out=[]
    for o in settings:
        ctl=replace(guarded,mode=o.parked,jaw=o.jaw,rest=o.hold,opening=o.release,dwell=o.opened,beam=o.spot)
        out+=try_all(job,[o],models,offset,ctl,Support)
    assert len(set(r['pose']for r in out))==1
    return out
if __name__=='__main__':
    batch_run(plans(restricted(C),[0]),'split_270101_1436.csv.gz',platform_test,5)

