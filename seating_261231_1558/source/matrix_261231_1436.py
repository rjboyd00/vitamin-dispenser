"""Sweep spatial offset and drive timing, with an isolated capsule and with full study piles."""
from steps_261231_1435 import *
import hashlib

def releases():
    # At z=40 mm, even a horizontal capsule at full radius starts below the z=45 wing.
    ps=singles(POSES)
    for p in ps:
        p['q'][0][2]=40.0
        p['signature']=hashlib.sha256((p['pill']+str(p['q'][0])).encode()).hexdigest()
    return ps

def grid(beta):
    return [saw(n,x,beta=beta) for n in (4,5,6,7,8) for x in (0,.25,.5,.75)]
PITCHES=grid(115)
TIMINGS=grid(33)+grid(60)+grid(90)+PITCHES
OTHERS=[SLIM,PHASE[-1],WALKS[2],WALKS[0],saw(5,.5,Pulse(True,False))]
ISOLATED=releases()
assert len(set(TIMINGS+OTHERS))==85
if __name__=='__main__':
    for k in TIMINGS+OTHERS:verify(k)
    batch('isolated',jobs(TIMINGS+OTHERS,ISOLATED,OFF,12.5,1),workers=13)
    assert len(runs('isolated'))==24*85
    execute('offset',PITCHES,SAMPLE,us=25)
