"""Paired round sharing trial. Three gap choices on R90 and a broader U051 control."""
from testset_261229_2334 import *
def sharing():
    ps=panel()
    groups=[]
    for p in ['far5','jp22','jp07','adderall']:
        for k,gap in [('R90',4.75),('R90',5.10),('R90',6.1),('U051',6.1)]:
            if p=='adderall' and k=='R90' and gap==5.10:continue # reuse the eight repeat sequences
            c=config(ps[p],k,(*DRUMS[k][:3],gap),0,'direct',30,name=f'{k}.gap{round(100*gap)}.0')
            groups.append(([c],range(4511,4519),3))
    return groups
if __name__=='__main__':
    run('sharing',sharing(),12)
