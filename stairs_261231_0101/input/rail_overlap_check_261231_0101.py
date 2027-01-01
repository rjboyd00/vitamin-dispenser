"""Evaluate only initial contact overlap, with full radii and production startup radii."""
from pathlib import Path
import csv, json, sys, tempfile, subprocess
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'feeding_261230_1529'/'input'
INLET=HERE.parents[1]/'inlet_study_261231_0017'
sys.path.insert(0,str(INLET/'source'))
from confirm_261231_0027 import PRIMARY
sys.path.insert(0,str(OLD))
from check_holdout_261230_1531 import configuration, SOURCE, SRC, text, stamp, geometry
from feed_261230_1530 import shape, solid, motion
SRC=INLET/'source'
assert 'contacts_261230_1440.hpp' in SOURCE
SOURCE=SOURCE.replace('contacts_261230_1440.hpp','feed_contacts_261230_1531.hpp')
from functools import lru_cache
@lru_cache(None)
def moving(drum):
    name=PRIMARY
    parts=shape(name,drum)
    freq,ry,rz,phase,lift,push,delay=motion(name)
    assert not (lift or push or delay) and phase==-1
    def positioned(o):
        v=np.array(o['vertices'],dtype=float)
        v[:,2]+=rz*{0:0,1:1,2:-1}[o['move']]
        return solid(v,o['rotor'],o['id'])
    return text([len(parts)])+''.join(map(positioned,parts))
def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else next(HERE.glob('rail_fills_*.json'))
    packs=json.loads(path.read_text())['packs']
    assert len(packs)==len({(p['seed'],p['pill']) for p in packs})==144
    prior=[p for f in ('benchmark_261230_1110','fresh_261230_1114','extended_261230_1443','holdout_261230_1530') for p in json.loads((OLD/(f+'.json')).read_text())['packs']]
    prior+=json.loads((INLET/'input/validation_261231_0017.json').read_text())['packs']
    assert len(prior)==420
    assert {p['seed'] for p in packs}==set(range(155401,155413))
    assert {p['signature'] for p in packs}.isdisjoint(p['signature'] for p in prior)
    def centers(pl):
        return {tuple(np.round(q[:3],7)) for p in pl for q in p['q']}
    assert len(centers(packs))==sum(len(p['q']) for p in packs) and centers(packs).isdisjoint(centers(prior))
    streams=[]
    for p in packs:
        base=configuration(p)
        g=geometry('G140-L04',p['drum'])
        assert base.count(g)==1
        streams.extend([base,base.replace(g,moving(p['drum']))])
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        exe=Path(d)/'t0'
        subprocess.run(['c++','-std=c++17','-O2','-I',str(SRC),'-x','c++','-','-o',str(exe)],input=SOURCE,text=True,check=True)
        lines=subprocess.check_output([str(exe)],input=text([len(streams)])+''.join(streams),text=True).splitlines()
    result=np.array([list(map(float,line.split())) for line in lines]).reshape(144,4)
    assert np.isfinite(result).all() and np.array_equal(result[:,:2],result[:,2:])

    dest=HERE/f'rail_overlaps_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['seed','pill','drum','base_full_mm','base_startup_mm','twelve_neat_full_mm','twelve_neat_startup_mm','signature'])
        for p,r in zip(packs,result):w.writerow([p['seed'],p['pill'],p['drum'],*r,p['signature']])
    print(dest)
    print('Max full and reduced overlaps in mm',result.max(0),'counts >0',np.sum(result>0,axis=0))
    print('Individual centers distinct',len(centers(packs)),'prior',len(centers(prior)))
    print('H22/H24',[(d,sum(p['drum']==d for p in packs)) for d in ('H22','H24')])
    assert result[:,1].max()==0, 'nonzero startup overlap in one or more packs'
if __name__=='__main__':main()
