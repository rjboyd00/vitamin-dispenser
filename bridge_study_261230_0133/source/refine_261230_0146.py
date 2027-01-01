"""Sensitivity on two of the four new seeds. Check both friction dependence and step size."""
from challenge_261230_0145 import *
if __name__=='__main__':
    experiment('refine',list(methods(.000125)),range(7201,7203),2,dispatch,9)
    experiment('grip',[c for c in methods(mu=.45) if c['stop']=='hoist'],range(7201,7205),2,dispatch,10)
