"""Change the two V motions independently. Keep all legacy collision shapes and timing."""
from families_261231_1232 import *
from itertools import product
from pathlib import Path

SOURCE=ROOT/'source'
engine.BIN=ROOT/'build/orbits_261231_1433'
def compile_orbits():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(SOURCE/'orbits_261231_1433.cpp'),'-o',str(engine.BIN)],check=True)

@dataclass(frozen=True)
class Pulse:
    stairs:bool=False
    wings:bool=False
    cycles:int=2
    gain:int=80
    trigger:int=2

    @property
    def code(self):
        if self==Pulse():return SLIM
        return f's{int(self.stairs)}v{int(self.wings)}_c{self.cycles}_g{self.gain}_t{self.trigger}'

    def register(self):
        if self.code!=SLIM:
            add(self.code,STAGES[SLIM],phase=-1 if self.stairs else 1,lift=self.gain/100,push=-self.trigger)
        return self.code

settings={p.register():p for p in map(lambda t:Pulse(*t),product([False,True],[False,True],[1,2,4],[45,80,100],[1,2,4]))}
def split_right(name,drum,parts):
    # Group 4 is unused on this rig. Assign only the right wing to its own motion.
    parts=standard_shape(name,drum,parts)
    if name in settings and settings[name].wings:
        assert [item['id'] for item in parts if item['move']>=3]==[130,131]
        parts=[dict(item,move=4) if item['id']==131 else item for item in parts]
    return parts
standard_shape=rails.reshape
rails.reshape=split_right
standard_motion=engine.motion
engine.motion=lambda name:standard_motion(name)+[settings.get(name,Pulse()).cycles]
PHASE=[Pulse(a,b).code for a,b in product([False,True],repeat=2)]
FRESH_PILES=json.loads((ROOT/'input/fresh_pulses_261231_1430.json').read_text())['packs']
HOLD=[p for p in FRESH_PILES if p['seed']<=155612]
EXTRA=[p for p in FRESH_PILES if p['seed']>155612]
assert len(HOLD)==72 and len(EXTRA)==48 and not ({p['signature'] for p in FRESH_PILES}&{p['signature'] for p in RESERVE})
def execute(tag,arms,piles,workers=13,us=12.5,law=OFF):
    assert law.endswith('_quiet') and len(set(arms))==len(arms)
    checklist(arms)
    return batch(tag,jobs(arms,piles,law,us,8),workers=workers)
if __name__=='__main__':
    compile_orbits()
    # Reproduce a block of old results in the same process as all phase changes.
    execute('phase',PHASE,VALID,workers=12)
