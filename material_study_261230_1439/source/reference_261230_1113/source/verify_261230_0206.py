"""Freeze two choices using exploration only. Confirm on fresh and unfamiliar capsule packs."""
from lip_261230_0205 import *
EXTRA=['BC1','jp38','BB1','BG1','BK1','BE1']
def pick():
    x=next(k for k in winners('cross') if '-T' in k)
    # Prefer a robust lip across both parent feeders rather than one shape's best outcome.
    rows=load('lip')
    def grade(i):
        pairs=[rank([r for r in rows if r['design']==f'{p}-L{i:02d}']) for p in ['G140','low']]
        return (max(a[0] for a in pairs),sum(a[0] for a in pairs),sum(a[2]+a[3]+a[4] for a in pairs),
                sum(a[1] for a in pairs),sum(a[6] for a in pairs),i)
    i=min(range(len(GRID)),key=grade)
    return ['flat','low','G140',x,f'low-L{i:02d}',f'G140-L{i:02d}']

if __name__=='__main__':
    names=pick()
    print(names,flush=True)
    group=[shape(p,k) for k in names for p in [*FRESH,*EXTRA]]
    experiment('verify',group,range(8601,8605),5,Transfer,14)
