"""Initial geometry check only, including the first prescribed rail offset. No feed cycle."""
import csv, json, sys, tempfile, subprocess, hashlib
from datetime import datetime
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.dont_write_bytecode=True
sys.path.insert(0,str(SRC))
from focus_261231_0108 import CAND,Setting,DATA,BASE,motion,shape,text,solid
TEST=r"""
#include "feed_contacts_261230_1531.hpp"
#include <iomanip>
int main(){
    int count;cin>>count;
    cout<<setprecision(17);
    while(count--){
        ContactModel rig;rig.read(cin);
        auto start=rig;start.p.r-=.15;
        rig.integrate({},0);start.integrate({},0);
        cout<<rig.initOverlap<<' '<<start.initOverlap<<'\n';
    }
}
"""
@lru_cache(None)
def geometry(arm):
    parts=shape(arm,'H24')
    out=text([len(parts)])
    for o in parts:
        v=np.array(o['vertices'],dtype=float)
        if o['move']:
            assert arm==CAND and o['move'] in (1,2)
            hz,ry,rz,phase,lift,push,control=motion(arm)
            assert phase==1 and not (lift or push) and control==1115
            v[:,2]+=rz*np.cos(np.deg2rad(control-1000))
        out+=solid(v,o['rotor'],o['id'])
    return out

def stream(p,arm):
    cfg=DATA['configs'][BASE][p['pill']]
    q=np.array(p['q'])
    q0=np.array(p['q_before_offset'])
    assert hashlib.sha256(q0.tobytes()).hexdigest()==p['signature']
    q0[:,:3]+=cfg['offset']
    assert np.array_equal(q,q0) and p['drum']=='H24'
    axes=Rotation.from_quat(q[:,[4,5,6,3]]).as_matrix()[:,:,2]
    settings=Setting(zones='12345678',pad_e=.40,pad_mu=.23,shake=0,us=12.5)
    s=settings.header(cfg,len(q))
    s+=''.join(text([*a[:3],*u,0,0,0,0,0,0]) for a,u in zip(q,axes))
    return s+geometry(arm)+settings.laws()

def main():
    dev, = HERE.glob('development_2*.json')
    hold = sorted(HERE.glob('holdback_2*.json'))
    assert len(hold) <= 1
    files = [dev] + hold
    packs = [p for f in files for p in json.loads(f.read_text())['packs']]
    assert len(packs)==48+240*len(hold)
    assert {p['seed'] for p in packs}==set(range(155941,155989)) | (set(range(155701,155941)) if hold else set())
    assert len({p['signature'] for p in packs})==len(packs)
    centers={tuple(np.round(q[:3],7)) for p in packs for q in p['q']}
    assert len(centers)==sum(len(p['q']) for p in packs)
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        exe=Path(d)/'geometry'
        subprocess.run(['c++','-std=c++17','-O2','-I',str(SRC),'-x','c++','-','-o',str(exe)],input=TEST,text=True,check=True)
        raw=text([2*len(packs)])+''.join(stream(p,arm) for p in packs for arm in ('reference',CAND))
        lines=subprocess.check_output([str(exe)],input=raw,text=True).splitlines()
    a=np.array([list(map(float,line.split())) for line in lines]).reshape(len(packs),4)
    assert np.isfinite(a).all() and np.array_equal(a[:,:2],a[:,2:])
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=HERE/f'startup_overlaps_{stamp}.csv'
    with out.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['seed','pill','drum','reference_full_mm','reference_startup_mm','inclined_full_mm','inclined_startup_mm','signature'])
        for p,v in zip(packs,a):w.writerow([p['seed'],p['pill'],p['drum'],*v,p['signature']])
    print(out,a.min(axis=0),a.max(axis=0))
    assert a[:,1].max()==0, 'startup interference'
if __name__=='__main__':main()
