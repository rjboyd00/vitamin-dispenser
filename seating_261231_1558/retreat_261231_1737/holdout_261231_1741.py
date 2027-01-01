"""Frozen validation of the selected gentle8 against 6 mm reference. Do not tune on this panel."""
from challenge_261231_1739 import *
def validation():
    tests=[(.00025,0,'nominal',False,12),(.00025,0,'nominal',True,12),(.000125,0,'nominal',False,6),(.0000625,0,'nominal',False,4),
           (.00025,-.10,'nominal',False,6),(.00025,.10,'nominal',False,6),(.00025,0,'slick',False,6),
           (.00025,0,'rough',False,6),(.00025,0,'slick',True,6),(.000125,0,'nominal',True,6)]
    jobs=[(c,['reference','gentle8'],760500000,n,dt,s,v,q)for c in TEST for dt,s,v,q,n in tests]
    random.Random(480).shuffle(jobs)
    run('holdout',jobs,4)
if __name__=='__main__':validation()
