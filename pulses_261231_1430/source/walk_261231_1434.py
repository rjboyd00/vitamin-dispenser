"""Staggered saws. Build the requested tooth mesh separately from shelf actuation."""
from experiment_261231_1433 import *
from lever_261231_1229 import plain,channel_module
from collections import Counter
cores={}
pitch=45.425/5
def staggered(pulse,offset=.5,control=1115):
    tag=f'walk{round(100*offset)}d{control-1090}_{pulse.code}'
    if tag in cores:return tag
    add(tag,STAGES[SLIM],phase=-1 if pulse.stairs else 1,lift=pulse.gain/100,push=-pulse.trigger,
        delay=control,stagger=offset)
    # The channel generator otherwise interprets burst gain and count as a moving hood and paddle.
    cores[tag]=tag+'_bare'
    cases[cores[tag]]=replace(cases[tag],lift=0,push=0)
    settings[tag]=pulse
    return tag
original_channel=channel_module.channel
def walking_channel(name,drum,parts):
    if name in cores:return plain(cores[name],drum,parts)
    return original_channel(name,drum,parts)
channel_module.channel=walking_channel
BASE_GRID=list(settings)
WALKS=[staggered(Pulse(a,b)) for a,b in product([False,True],repeat=2)]
MAIN=WALKS[-1]
WALK_GRID=[staggered(settings[name]) for name in BASE_GRID if settings[name].stairs and settings[name].wings]
# At the vertical crossover the relative forward separation is 2*2.7*sin(beta-90).
# 57 degrees gives a separation of 4.53 mm, close to half pitch (4.5425 mm).
LINKED=[staggered(Pulse(True,b),.5,1147) for b in (False,True)]
def verify_mesh(a):
    geom=shape(a,'H24')
    c=cases[a]
    assert all(o['role']!='pusher' and (o['role']!='cover' or not o['move']) for o in geom)
    def cuts(k):
        teeth=[o for o in geom if o['move']==k]
        assert all(o['role']=='capped_v' for o in teeth)
        begin=[min(v[1] for v in o['vertices']) for o in teeth]
        return np.round([*begin,max(v[1] for v in teeth[-1]['vertices'])],4)
    left,right=cuts(1),cuts(2)
    assert np.allclose(np.diff(left),pitch)
    assert np.allclose(right[1:-1]-left[1:],-pitch*c.stagger)
    assert [o['move'] for o in geom if o['id']>=130]==[3,4 if settings[a].wings else 3]
    assert all(o['id'] in (60,61,130,131) for o in geom if o['move'])
    return left,right
if __name__=='__main__':
    for a in cores:verify_mesh(a)
    print(MAIN,verify_mesh(MAIN),engine.motion(MAIN),LINKED)
