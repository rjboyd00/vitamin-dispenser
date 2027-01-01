"""Each wing has a separate load channel even at equal phase. Measure gaps in replenishment."""
from hoppers_261231_1445 import *
from functools import lru_cache
MATCH=json.loads((ROOT/'input/matched_piles_261231_1445.json').read_text())['packs']
def build():
    original=(ROOT/'source/orbits_261231_1433.cpp').read_text()
    def fix(s,a,b):
        assert s.count(a)==1,a
        return s.replace(a,b)
    src=fix(original,'double pulseCycles=2','double right=1; double pulseCycles=2')
    src=fix(src,'>>control>>pulseCycles;', '>>control>>pulseCycles>>right;')
    src=fix(src,'pos[4]=pos[3]*(-1.);vel[4]=vel[3]*(-1.);','pos[4]=pos[3]*right;vel[4]=vel[3]*right;')
    src=fix(src,'#include "measure_261231_1227.hpp"','''#include "measure_261231_1227.hpp"
    int drySamples=0,spans=0,chains=0,full=0,longest=0,activeRun=0;
    void observe(){
        if(!watching || it%(25000/p.stepsUs))return;
        ++full;
        if(activeNow || !stagedNow){activeRun=0;return;}
        ++drySamples;
        bool direct=false,pairLink=false;
        for(int i=0;i<p.n;i++){
            auto &a=b[i];if(a.out || a.flags[p.n+4]!=it)continue;
            if(a.flags[p.n+5]==it)direct=true;
            for(int j=0;j<p.n;j++){
                if(i!=j && !b[j].out && a.flags[j]==it && b[j].flags[p.n+5]==it)pairLink=true;
            }
        }
        spans+=direct;chains+=!direct&&pairLink;
        activeRun=(direct||pairLink)?activeRun+1:0;
        longest=max(longest,activeRun);
    }''')
    src=fix(src,'        measure();','        measure();observe();')
    src=fix(src,'            watching=true;', '            drySamples=spans=chains=full=longest=activeRun=0;watching=true;')
    src=fix(src,',bursts,crossings"',',bursts,load_ticks,dry_ticks,one_ticks,two_ticks,span_run_ticks,crossings"')
    src=fix(src,"<<bursts<<',';","<<bursts<<','<<full<<','<<drySamples<<','<<spans<<','<<chains<<','<<longest<<',';")
    engine.BIN=ROOT/'build/hoppers_261231_1447'
    subprocess.run(['c++','-O3','-std=c++17','-I',str(ROOT/'source'),'-x','c++','-','-o',str(engine.BIN)],input=src,text=True,check=True)
    validate_hoppers()
    old=engine.motion
    for n in HOPPERS:settings[n]=replace(settings[n],wings=True)
    engine.motion=lambda n:old(n)+[(-1 if n.endswith('_alt') else 1)]
    engine.shape.cache_clear();engine.walls.cache_clear()
    for a,b in PAIRS.values():
        assert engine.walls(a,'H24')==engine.walls(b,'H24')
def pick():
    data=runs('hopper')
    assert len(data)==len(HOPPERS)*12
    top=winner(data,[n for n in HOPPERS if n not in PAIRS['straight']])
    key=next(k for k,t in PAIRS.items() if top in t)
    return PAIRS['straight']+PAIRS[key]
if __name__=='__main__':
    build()
    batch('hopper',jobs(HOPPERS,SENS1,OFF,25,5),workers=4)
    print('Matched hoppers',pick(),flush=True)
    execute('hoppercheck',pick(),MATCH,workers=5)
