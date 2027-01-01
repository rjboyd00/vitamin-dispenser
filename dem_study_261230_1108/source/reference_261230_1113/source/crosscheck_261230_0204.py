"""Screen several choices per parent and keep matched parents for direct ablation."""
from transition_261230_0204 import *

def shortlist():
    allk=winners('transition')
    out=[]
    for k in parents():
        # T00 is exactly the parent. Include it once, under its original name.
        variants=[x for x in allk if x.startswith(k+'-') and not x.endswith('-T00')]
        out.extend([k,*variants[:2]])
    return out

if __name__=='__main__':
    ks=shortlist()
    print(ks,flush=True)
    experiment('cross',[named(p,k) for k in ks for p in FRESH],range(8401,8404),2,Transfer,14)
