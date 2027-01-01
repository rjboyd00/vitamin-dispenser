"""Fixed pair of additions on the 60 additional models. Pass criteria unchanged."""
from watch_270101_1317 import *
pauseonly=replace(zero,name='settle',after=14)
testdrive=replace(lowdrive,name='settle_limit',after=14)
if __name__=='__main__':
    panel=new_panel()
    if sys.argv[-1]=='challenge':
        bad=[(3635,'solo',2),(11611,'solo',1),(663,'pile',1),(6067,'solo',1),(1782,'pile',1),(4290,'solo',1)]
        jobs=[(*t,us,1)for us in (62.5,31.25)for t in bad]
        def repeat(job):
            models,_,off=section(1 if job[0] in assignment else 2)
            return one(job,(pauseonly,testdrive),models,off)
        run_batch(jobs,'catchup_270101_1318.csv.gz',repeat,2)
    else:
        run_batch(plans(panel,range(3)), 'pace_270101_1318.csv.gz',
               partial(one,opts=[pauseonly,testdrive],models=panel,offset=121000000),7)

