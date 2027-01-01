"""Check sensitivity of the timed loading result on the same randomized starts."""
from pulse_261229_1649 import *
if __name__=='__main__':
    c=profile('timing_261229_1649','pause_long')
    settings={'nominal':{},'friction15':{'mu':.15},'friction45':{'mu':.45},'half_time_step':{'step':.00025},
        'torque6':{'torque':.006},'torque24':{'torque':.024}}
    cases=[c|{'name':name}|extra for name,extra in settings.items()]
    experiment(cases,list(range(301,321)),1,'tolerance',6)
