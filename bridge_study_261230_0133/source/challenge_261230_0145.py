"""Previously unused fills. Hold the feed schedule fixed between the two covered channels."""
from transfer_261230_0143 import *
from retry_261230_0143 import Retry

class RetryRail(RailTrial,Retry):
    geometry=RaisedSlide

def methods(step=.00025,mu=.9):
    for p in FRESH:
        for c in (plan(p,'still','free'),plan(p,'rake','hoist',mu),case(p),case(p,grip=mu)):
            c.update(step=step)
            yield c

class Unified:
    def __init__(self,runner):
        self.runner=runner
    @property
    def full(self):return self.runner.full
    def run(self,n):
        out=[]
        for r in self.runner.run(n):
            out.append(dict(dict.fromkeys(['entries','lined','approach_deg','retry','pass1','pass2'],''),**r))
        return out

def dispatch(c,*args):
    trials={'still.free':HoistTrial,'rake.hoist':Retry,'roof':Transfer,'roof.hoist':RetryRail}
    return Unified(trials[c['name']](c,*args))

if __name__=='__main__':
    experiment('challenge',list(methods()),range(7201,7205),2,dispatch,8)
