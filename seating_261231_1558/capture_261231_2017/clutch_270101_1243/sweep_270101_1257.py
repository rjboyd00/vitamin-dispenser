"""Separate numerical and drive-inertia sensitivities from fresh-start comparisons."""
from guard_270101_1251 import *
light=replace(debounce,name='light',inertia=160,mass=6)
heavy=replace(debounce,name='heavy',inertia=1500,mass=24)
def variants(job):return test(job,[light,heavy],80000000,Center)
if __name__=='__main__':
    keys=[(i,l,r)for r in range(4)for l in loads for i in (2074,9013,7962,12717)]
    batch([(*q,31.25,1)for q in keys],'fine_270101_1257.csv.gz',challenge_time,4)
    batch([(*q,62.5,1)for q in keys],'inertia_270101_1257.csv.gz',variants,4)
