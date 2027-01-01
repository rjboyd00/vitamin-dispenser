"""Fresh five-command check of the screened moving cover and a yielding zero-stroke control."""
from floating_261230_0155 import *
from challenge_261230_0145 import Unified

def run(c,*args):
    runner=LiftTrial if c['agitator']=='moving_cover' else Transfer
    if runner==LiftTrial:runner=Floating
    return Comparable(runner(c,*args))

class Comparable(Unified):
    def run(self,n):
        seq=self.runner.run(n)
        for r in seq:
            for k in ('ramp_contact_ms','max_segment_N','ag_N','ag_contact_ms','lift_at_close','lift_travel','lift_cap_ms','lift_end'):
                r.setdefault(k,'')
        return seq

if __name__=='__main__':
    cases=[c for p in FRESH for c in (hood(p,'tall'),variant(p,'tall',0.),variant(p,'tall',2.5))]
    experiment('replicate',cases,range(7401,7405),5,run,13)
