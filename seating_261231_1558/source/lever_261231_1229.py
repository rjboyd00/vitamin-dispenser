"""Proportional orbit at a shelf driven directly by the same stair motion."""
from flow_261231_1228 import *
import feed_261230_1530 as engine
engine.BIN=ROOT/'build/coupled_261231_1229'
def compile_link():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/follower_261231_1229.cpp'),'-o',str(engine.BIN)],check=True)
# In the original channel generator, lift also raises a cover. Construct on the unchanged channel.
from channel_261230_1533 import channel as plain
import channel_261230_1533 as channel_module
def channel(name,drum,geom):
    return plain(CAND if name in STAGES and cases[name].lift else name,drum,geom)
channel_module.channel=channel
@dataclass(frozen=True)
class Split(Shelf):
    def parts(self):
        a,b=super().parts()
        return [a,dict(b,move=0)]
NEXT=[BARE,'vee15_fixed','vee15_link','front13_fixed','front13_link','side12_fixed']
for form,gap in [('vee',12),('vee',15),('front',13),('rear',13),('side',12)]:
    for scale in (.18,.35,.55):
        NEXT.append(add(f'{form}{gap}_r{int(round(scale*100))}',Shelf(form,gap,moving=3),lift=scale))
for g in [11,14]:
    for scale in [.35,.65,1.]:
        NEXT.append(add(f'split{g}_r{int(round(scale*100))}',Split('vee',g,moving=3),lift=scale))
if __name__=='__main__':
    compile_link()
    checklist(NEXT)
    batch('lever',jobs(NEXT,NEW[12:20],OFF,25,7),workers=13)
