"""Ideal count feedback for a two-orbit pulse. A control option, not a passive cam."""
from pulse_261231_1230 import *
engine.BIN=ROOT/'build/linked_261231_1231'
def compile_drive():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/clutch_261231_1231.cpp'),'-o',str(engine.BIN)],check=True)
def clutch(kind,g,gain,minimum=2,height=45):
    return add(f'{kind}{g}_low{minimum}_r{round(gain*100)}_z{height}',Shelf(kind,g,height,.67,3),lift=gain,push=-minimum)
GATED=['vee15_fixed',BARE]
for f,g in [('vee',11),('vee',12),('vee',13.5),('vee',15),('side',12),('front',13)]:
    for gain in (.24,.45,.8):
        GATED.append(clutch(f,g,gain))
if __name__=='__main__':
    compile_drive();checklist(GATED)
    batch('clutch',jobs(GATED,NEW[28:36],OFF,25,7),workers=12)
