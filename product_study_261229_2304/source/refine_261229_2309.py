"""Independent effects of guide removal, a half step, and uncertain dimensions."""
from batch_261229_2305 import run,model,DATA
from select_261229_2308 import choose
import sys
BRACKETS={
 'zetia':[(8.1,4.1,2.4),(8.25,4.65,2.6)],
 'zoloft':[(10.,4.2,2.9),(10.3,4.6,3.9)],
 'adderall':[(9.,9.,3.),(9.,9.,4.2)],
 'd3':[(10.,4.,4.),(12.,5.,5.)],
 'multi':[(17.,7.,5.),(22.,9.,7.)],
 'oil':[(25.,8.,8.),(25.,9.,9.)]}
def bare(p):
    return model(p,'edge',name='bare',guide=False,lane=30.4)
def sensitivity():
    pick=choose()
    cases=[]
    for p,(lo,hi) in BRACKETS.items():
        for variant,(L,W,H) in [('low',lo),('high',hi)]:
            # Deliberately leave the nominal pocket, mass, and friction unchanged.
            c=model(p,pick[p],length=L,diameter=W,thickness=H)
            c['pill']=p+'_'+variant
            cases.append([c])
    return cases
if __name__=='__main__':
    pick=choose()
    if sys.argv[1]=='bare':run([[bare(p)] for p in DATA],range(2401,2413),2,'bare',5)
    if sys.argv[1]=='step':
        run([[model(p,pick[p],step=.000125)] for p in DATA],range(2401,2407),1,'step',5)
    if sys.argv[1]=='sizes':run(sensitivity(),range(2601,2607),1,'sizes',5)
