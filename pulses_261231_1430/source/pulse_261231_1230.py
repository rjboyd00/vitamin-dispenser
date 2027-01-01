"""Drum-position window couples an existing stair orbit to a reservoir once per index."""
from lever_261231_1229 import *
engine.BIN=ROOT/'build/intermittent_261231_1230'
def compile_cam():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/cam_261231_1230.cpp'),'-o',str(engine.BIN)],check=True)
def pulse(kind,gap,gain,half,base=45,slope=.67,throat=30):
    return add(f'{kind}{gap}_g{round(gain*100)}_h{half}_z{base}_s{round(slope*100)}_t{throat}',Shelf(kind,gap,base,slope,3,throat),lift=gain,push=half)
PULSE=['vee15_fixed','vee15_link','front13_fixed','vee15_r35',BARE]
for f,g in [('vee',12),('vee',15),('front',13),('side',12)]:
    for gain,half in [(.22,7),(.4,7),(.65,7),(.35,16),(.85,16),(.35,30)]:
        PULSE.append(pulse(f,g,gain,half))
if __name__=='__main__':
    compile_cam();checklist(PULSE)
    batch('pulse',jobs(PULSE,NEW[20:28],OFF,25,7),workers=13)
