"""Prospective matched comparison on fresh fills, fixed drum lock and compliant control, and three stroke directions."""
from motion_261230_0027 import *
PANEL=['jp33','jp37','BC1','jp38','BG1','BK1','size00','oil']
PLANS=['fixed','zero','Y','Z','YZ']
def arms():
    sel=choose()
    out=[(*k,m) for k in sel for m in PLANS]
    for k in [('direct','standard'),('shelf','standard')]:
        if k not in sel:out.append((*k,'fixed'))
    return out
if __name__=='__main__':
    print(arms(),flush=True)
    experiment('compare',[design(p,a,b,m) for p in PANEL for a,b,m in arms()],range(6201,6207),2,Oscillation,12)
