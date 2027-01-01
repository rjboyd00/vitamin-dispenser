"""Follow-up controls at the same 12 Hz and radius as the promoted case."""
from confirm_261231_0027 import *
P=REG[PRIMARY]
CAP=variant('hood_only',FAST,Entry(hood=P.hood))
RAMP=variant('ramp_only',FAST,replace(P,hood=0))
STAGE=[(CAP,OFF),(RAMP,OFF)]
if __name__=='__main__':batch('parts',tasks(STAGE,12.5),workers=3)
