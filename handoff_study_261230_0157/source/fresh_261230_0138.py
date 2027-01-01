"""New starts. Compare the same chute, shaker, cavity, and schedule for three turns."""
from hoist_261230_0137 import *
FRESH=['BA1','BF1','BH1','BI1','BJ1','size00']
PAIRS=[('still','free'),('rake','free'),('still','hoist'),('rake','hoist')]
def groups(profiles=FRESH):
    return [plan(p,a,b) for p in profiles for a,b in PAIRS]
if __name__=='__main__':
    experiment('fresh',groups(),range(7101,7109),3,HoistTrial,12)
