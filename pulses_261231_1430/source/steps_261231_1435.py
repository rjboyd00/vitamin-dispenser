"""Full pitch and offset comparisons on the 45.425 mm runway."""
from walk_261231_1434 import *

RUN=45.425
def saw(n,offset,p=Pulse(True,True),beta=33):
    key=f'n{n}_x{round(offset*100)}_b{beta}_{p.code}'
    if key in cores:return key
    add(key,STAGES[SLIM],phase=-1 if p.stairs else 1,lift=p.gain/100,push=-p.trigger,
        delay=1000+beta,stagger=offset,teeth=n)
    cores[key]=key+'_bare'
    cases[cores[key]]=replace(cases[key],lift=0,push=0)
    settings[key]=p
    return key
def verify(name):
    g=shape(name,'H24')
    c=cases[name]
    assert all(o['role']!='pusher' and (o['role']!='cover' or not o['move']) for o in g)
    assert [o['move'] for o in g if o['id']>=130]==[3,4 if settings[name].wings else 3]
    seq=[]
    for side in (1,2):
        v=[np.array(o['vertices']) for o in g if o['move']==side]
        edges=[t[:,1].min() for t in v]+[v[-1][:,1].max()]
        assert np.allclose([edges[0],edges[-1]],[-70.15,-24.725])
        assert np.allclose(np.diff(edges)[1:-1],RUN/c.teeth)
        seq.append(np.array(edges))
    if c.stagger:
        assert np.allclose((seq[0][1:]-seq[1][1:-1]),c.stagger*RUN/c.teeth)
    else:assert np.allclose(*seq)
    return seq
GRID=[saw(n,x) for n in [4,5,6,7,8] for x in (0,.25,.5,.75)]
WALK=saw(5,.5)
EXPERIMENTS=[*GRID, MAIN,WALKS[2],WALKS[0],saw(5,.5,Pulse(True,False)),saw(5,.5,beta=90),SLIM,PHASE[-1]]
SAMPLE=[p for p in VALID if p['seed']==155501]
if __name__=='__main__':
    for k in EXPERIMENTS:verify(k)
    if not engine.BIN.exists():compile_orbits()
    execute('tooth',EXPERIMENTS,SAMPLE,us=25)
