"""Try sharing just five pockets across the eight prior examples. Deliberate stress test."""
from testset_261229_2334 import *
# All six short items get a common 5.4 mm chute and only three drums.
FIVE={'R':(4.25,8.25,7.65,5.40),'B':(4.75,10.15,11.35,5.4),
      'N':(5.,5.65,11.35,5.4),'VIT':DRUMS['VIT'],'GEL':DRUMS['GEL']}
CHOICES={'far5':'R','adderall':'B','far10':'B','zetia':'N','zoloft':'N','d3':'N','multi':'VIT','oil':'GEL'}
SINGLE=dict(far5='R71',adderall='R90',far10='U058',zetia='U008',zoloft='U036',d3='A083',multi='VIT',oil='GEL')
if __name__=='__main__':
    jobs=[]
    for p,k in CHOICES.items():
        options=[config(CASES[p],k,FIVE[k],t,'direct') for t in (0,15)]
        if SINGLE[p]!=k:options.append(config(CASES[p],SINGLE[p],DRUMS[SINGLE[p]],0,'direct'))
        jobs.append((options,range(3541,3549),2))
    run('targets',jobs,5)
