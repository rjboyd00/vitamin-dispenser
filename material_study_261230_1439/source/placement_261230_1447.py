"""Exploratory follow-up on the comparison piles after instrumenting the first strike."""
from extend_261230_1445 import *
def local_cases():
    elastic=CASES['elastic']
    return dict(rim_smooth=setting('8',FACE),pocket_smooth=setting('67',FACE),
        rim_elastic=setting('8',elastic),ramp_elastic=setting('1',elastic),
        all_smooth=setting(ALL,FACE),low23=finalists()['low23'],
        rim_grip_faced=dual(ALL,FACE,'8',FOAM))
if __name__=='__main__':
    arms={name: s if isinstance(s,Mix) else Mix(**asdict(s)) for name,s in local_cases().items()}
    batch('placement',trials(arms,HOLD,[12.5]),workers=8)
