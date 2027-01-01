"""Factorial change at the drop. Each parent keeps its upstream reservoir and cover."""
from follow_261230_0202 import *
class TransferSlide(Slide):
    def funnel(self):
        super().funnel()
        c=self.c;h=c['lane']/2
        if c['fence']:
            # Two fixed wings cover side paths above the lower V banks.
            a=c['right'][0][0]+c['fence_gap']
            for k in [-1,1]:
                self.hull([(k*x,y,z) for y,w in [(-h-c['fence'],a+5),(-h,a)]
                           for x in [w,16] for z in [23,88]])
class Transfer(Precision):
    geometry=TransferSlide

def parents():
    g=[k for k in winners('follow') if k in DESIGNS]
    def quality(k):
        a=[r for r in load('follow') if r['design']==k]
        return sum(r['first_angle']!='' and r['first_angle']<=15 for r in a)
    early=max(g[2:],key=quality)
    return [*g[:2],early,'low']

CHANGES=list(itertools.product([0,1,2],[0,1,2],[0,1]))
def transfer(p,parent,index,**settings):
    wing,exit_style,bowl=CHANGES[index]
    c=make(p,parent)
    h=c['lane']/2
    c.update(parent=parent,fence=[0,10,18][wing],fence_gap=[0,.4,0][wing],
             name=f'{parent}-T{index:02d}',exit_style=exit_style,bowl=bowl)
    if exit_style:
        c.update(toe_len=[0,9,13][exit_style],toe_grade=[0,.08,.23][exit_style],
                 lip_z=[0,25.,28.][exit_style])
    if bowl:
        # The pocket opens earlier and allows 0.2 mm extra at each end.
        c['span']+=.4
        for k,flank in zip([-1,1],c['flanks']):
            flank[-2][1]-=.95
            flank[-1][0]+=k*.75
        c['cut']=c['flanks'][0][::-1]+c['flanks'][1]
    c.update(settings)
    return c

def named(p,k):
    if '-T' not in k:return make(p,k,fence=0)
    parent,index=k.split('-T')
    return transfer(p,parent,int(index))
if __name__=='__main__':
    group=parents();print(group,flush=True)
    experiment('transition',[transfer(p,k,i) for p in FRESH for k in group for i in range(len(CHANGES))],
               [8301],1,Transfer,14)
