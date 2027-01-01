"""Compare startup behavior and repeated cycles on unseen randomized bottle loads."""
from pulse_261229_1649 import *
if __name__=='__main__':
    cfg=chosen()[-1]
    cases=[dict(cfg,name='continuous',continuous=True,cutoff=0.),
           dict(cfg,name='steady_long',continuous=True,cutoff=0., dwell=.56),
           dict(cfg,name='pause_long',cutoff=.38,dwell=.56)]
    experiment(cases,list(range(301,341)),5,'timing',8)
