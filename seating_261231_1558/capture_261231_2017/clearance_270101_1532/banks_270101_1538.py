"""Preselect a shallower transverse bank, then test it on the other 65 models before further optimization."""
from limit_270101_1536 import *
shallow=Bank('shallow',rise_per_mm=.50)
banks=[Bank('grade15',rise_per_mm=.15),Bank('grade30',rise_per_mm=.30),
       Bank('grade70',rise_per_mm=.70),Bank('grade90',rise_per_mm=.90),
       Bank('foot1',foot=1.,rise_per_mm=.50),Bank('foot24',foot=2.4,rise_per_mm=.50),
       Bank('soft_end',rise_per_mm=.50,bevel=1.10),Bank('footFar',foot=2.9,rise_per_mm=.30)]
def follow(job):
    t,r=reproduce(job,p=shallow)
    end=checks(t,r)[-1]
    r.update({'last_'+k:v for k,v in end.items()if k not in r})
    return [r]
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='all':
        run_study(plans(group17,range(3)),'all_270101_1538',follow,5)
    elif mode=='extra':
        run_study(plans(learn_ids,[0]),'extra_270101_1538',lambda job:compare(job,banks,438000000,impl=Motion),5)
    elif mode=='new':
        run_study(plans(group17,range(2),31.25),'new_270101_1538',lambda job:compare(job,[baseline,shallow],591000000,impl=Motion),7)
    else:raise ValueError(mode)
