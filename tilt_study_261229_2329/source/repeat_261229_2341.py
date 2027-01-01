"""Fresh repeat trials of two selected round drums and an oil chute diagnostic."""
from testset_261229_2334 import *
if __name__=='__main__':
    groups=[]
    for p,k in [('far5','R71'),('adderall','R90')]:
        groups.append(([config(CASES[p],k,DRUMS[k],0,'direct',30)],range(4511,4519),5))
    groups.append(([config(CASES['oil'],'GEL',DRUMS['GEL'],0,f,30) for f in ('shelf','direct')],range(4511,4519),2))
    run('repeat',groups,5)
