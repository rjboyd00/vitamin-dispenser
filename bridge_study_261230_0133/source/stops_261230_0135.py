"""Cross each screened agitator with both holdbacks on the same 30 starts."""
from active_261230_0134 import *
if __name__=='__main__':
    experiment('stops',[setup(p,a,b) for p in SCREEN for a in ['still','lift','toe','rake']
                         for b in ['brake','finger']],range(6201,6207),2,ActiveTrial,13)
