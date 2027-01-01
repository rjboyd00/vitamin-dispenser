import sys
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parent/'source'))
from check_261231_1232 import *
def matched():
    groups=group(records('held'),'design','signature')
    for p in VALID:
        a,b=(groups[(k,p['signature'])] for k in (FIX,SENSE))
        if a and b:yield p,a,b
if __name__=='__main__':
    for p,a,b in matched():
        print(p['pill'],p['seed'],len(p['q']))
        for g in a,b:
            print(' '.join(''.join(t[k]+',' for t in g)+'   ' for k in 'on_stair visitors bursts drops clean'.split()))
