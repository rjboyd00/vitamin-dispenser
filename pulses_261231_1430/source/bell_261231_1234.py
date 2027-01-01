"""Opposite horizontal bell cranks driven by the Y component of the existing orbit."""
from families_261231_1232 import *
engine.BIN=ROOT/'build/bell_261231_1234'
def rebuild_slide():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/bell_261231_1234.cpp'),'-o',str(engine.BIN)],check=True)
@dataclass(frozen=True)
class Slide(Shelf):
    def parts(self):
        a,b=super().parts()
        return [dict(a,move=3),dict(b,move=4)]
def slide(rest,extended,angle):
    n=f'jaw_{rest:g}_{extended:g}_{angle}'
    return add(n,Slide('vee',extended),lift=10+(extended-rest)/2,push=angle)
SLIDES=[slide(a,b,h) for a,b in [(9.5,13.5),(10.5,13.5),(10.5,15.5)] for h in (0,16,30)]
if __name__=='__main__':
    rebuild_slide();checklist(SLIDES)
    batch('slide',jobs(SLIDES+[FIX,SENSE],NEW[48:56],OFF,25,7),workers=4)
