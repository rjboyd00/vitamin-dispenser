"""Try two asymmetric upper ramps. Preserve the straight lower walls and trough clearances."""
from motion_261230_0027 import *
from checks_261230_0030 import metrics
from compare_261230_0028 import PANEL
def stagger(p,mode):
    c=design(p,'track','cradle')
    if mode=='left':
        c['left'][1][1]=29
    elif mode=='right':
        c['right'][1][1]=29
    else:assert mode=='original'
    c['name']=mode
    return c

def selected():
    out=[]
    for k in ['left','right']:
        a=metrics(list(group([r for r in get('ramps') if r['design']==k],lambda x:(x['pill'],x['seed'])).values()))
        print(k,a,flush=True)
        out.append((-a['two'],a['all_multi'],a['all_flags'],a['all_stall'],k))
    return min(out)[-1]
if __name__=='__main__':
    ps=[p for p in PANEL if p not in ('jp33','jp37','oil')]
    experiment('ramps',[stagger(p,k) for p in ps for k in ('left','right')],range(6201,6207),2,Oscillation,12)
    best=selected()
    print('Selected',best,flush=True)
    check=['BF1','BH1','BI1','BJ1','size00']
    experiment('rampcheck',[stagger(p,k) for p in check for k in ['original',best]],range(6501,6507),2,Oscillation,12)
