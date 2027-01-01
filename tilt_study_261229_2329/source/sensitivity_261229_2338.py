"""Holdout checks reuse pile 4001 for each shape. One change at a time."""
from holdout_261229_2337 import *
def experiments():
    jobs=[]
    for k,ps in stratified().items():
        for i,p in enumerate(ps[4:]):
            nominal=config(p,k,DRUMS[k],0,'direct')
            checks=[config(p,k,DRUMS[k],0,'shelf'),dict(nominal,step=.000125,name=f'{k}.fine.0')]
            # For the first half of each stratum check surface uncertainty and end play.
            if i<4:
                checks.extend([dict(nominal,mu=mu,name=f'{k}.mu{round(100*mu)}.0') for mu in (.18,.46)])
                checks.append(config(p,k,DRUMS[k],15,'direct',offset_y=.40,name=f'{k}.end.15'))
            jobs.append((checks,[4001],1))
    return jobs
if __name__=='__main__':
    assert choice()=='direct'
    run('sensitivity',experiments(),4)
