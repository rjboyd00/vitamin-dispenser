"""Replay archived failed fills and collect positive contact vectors before integration."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv,time,sys,subprocess
import numpy as np
HERE=Path(__file__).resolve().parent
STAGE=HERE.parents[1]/'staging_261231_1226'
SRC=STAGE/'source'
sys.path.insert(0,str(SRC))
from families_261231_1232 import SLIM,VALID,OFF,engine

DT=12.5e-6
def read_archive():
    with (STAGE/'results/extras_261231_1232.csv').open() as f:
        ref=defaultdict(list)
        for row in csv.DictReader(f):
            if row['design']==SLIM and row['case']==OFF:
                assert float(row['us'])==12.5 and int(row['cycles'])==8
                ref[row['signature']].append(row)
    assert len(ref)==len(VALID)==48
    selected={p['signature']:p for p in VALID if any(not int(r['clean']) for r in ref[p['signature']])}
    assert len(selected)==28
    values=[(p,ref[k]) for k,p in selected.items()]
    return sorted(values,key=lambda item:min(0 if r['status']=='stall' else 1 if float(r['feed_ms'])>=10 else 2 for r in item[1]))
FIELDS='step turn phase body peer part wall contact_key x y z ux uy uz cx cy cz nx ny nz force_N overlap_mm fx fy fz rotor_Nmm theta drive_Nmm net_Nmm omega v_opposed_N u_opposed_N burst_s wing_y wing_z wing_vy wing_vz stair_y stair_z active'.split()

DECLARATIONS=r"""
    ofstream audit;
    int turnID=0,phaseID=0,stallLo=0,stallHi=-1,activeAtStart=0;
    double timeAfterBurst=0;
    struct Datum{
        int peer,id,wall,key;
        V c,n;
        double force,overlap;
        V f;
        double drag;
    };
    vector<Datum> data[32];
    void capture(int i,double v,double u,double motor){
        bool window=it>=stallLo && it<=stallHi;
        auto &a=b[i];
        if(!window && max(v,u)<.5)return;
        if(window && a.flags[p.n+1]!=it && max(v,u)<.5)return;
        for(auto &q:data[i]){
            double r[]={double(it),double(turnID),double(phaseID),double(i),double(q.peer),double(q.id),double(q.wall),double(q.key),
                a.x.x,a.x.y,a.x.z,a.u.x,a.u.y,a.u.z,q.c.x,q.c.y,q.c.z,
                q.n.x,q.n.y,q.n.z,q.force*1e-6,q.overlap,q.f.x*1e-6,q.f.y*1e-6,q.f.z*1e-6,q.drag*1e-6,
                theta,motor*1e-6,torque*1e-6,omega,v,u,timeAfterBurst,pos[3].y,pos[3].z,vel[3].y,vel[3].z,
                pos[1].y,pos[1].z,double(activeAtStart)};
            audit.write(reinterpret_cast<const char*>(r),sizeof r);
        }
    }
"""
CONTACT=r"""
        data[i].push_back({j,id,pair?-1:(key-p.n)/3,hit.key,hit.p,n,fn,hit.overlap,f,rot?-cross(arm2,f).y-torqueR.y:0.});
        if(pair)data[j].push_back({i,-1,-1,hit.key,hit.p,n*(-1),fn,hit.overlap,f*(-1),0.});
"""
def patch(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def compile_sensor(tmp):
    k=(SRC/'feed_contacts_261230_1531.hpp').read_text()
    k='#include <fstream>\n'+patch(k,'struct ContactModel {','struct ContactModel {'+DECLARATIONS)
    k=patch(k,'a.normal(j,normal,it);',CONTACT+'a.normal(j,normal,it);')
    k=patch(k,'++it;torque=motor;','++it;torque=motor;for(int k=0;k<p.n;k++)data[k].clear();')
    k=patch(k,'feedForce=max(feedForce,u);','capture(int(&a-b.data()),v,u,motor);feedForce=max(feedForce,u);')
    (tmp/'feed_contacts_261230_1531.hpp').write_text(k)
    src=(SRC/'validation_261231_1232.cpp').read_text()
    src=patch(src,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','''rig.audit.open(argv[1],ios::binary);
        ifstream window(string(argv[1])+".window");
        if(!(window>>rig.stallLo>>rig.stallHi)||!rig.audit)throw runtime_error("audit input missing");''')
    src=patch(src,'integrate({0,p.side','timeAfterBurst=t-startBurst;activeAtStart=activeNow;integrate({0,p.side')
    src=patch(src,'if(k)hold(goal+p.initial,.22);','turnID=k+1;phaseID=1;if(k)hold(goal+p.initial,.22);')
    src=patch(src,'turn(goal);','phaseID=2;turn(goal);')
    src=patch(src,'watching=true;','phaseID=3;watching=true;')
    src=patch(src,'if(stop.empty())turn(goal+pi);','phaseID=4;if(stop.empty())turn(goal+pi);')
    src=patch(src,'hold(goal+pi,.13);turn(goal+2*pi+p.initial);','phaseID=5;hold(goal+pi,.13);phaseID=6;turn(goal+2*pi+p.initial);')
    (tmp/'sensor.cpp').write_text(src)
    engine.BIN=tmp/'sensor'
    subprocess.run(['c++','-std=c++17','-O3','-I',str(SRC),str(tmp/'sensor.cpp'),'-o',str(engine.BIN)],check=True)

def replay(args):
    tmp,p,expected=args
    path=tmp/f"{p['pill']}_{p['seed']}.bin"
    stalled=expected[-1]['status']=='stall'
    end=round(float(expected[-1]['end_s'])/DT)
    span=(end-round(.2/DT)+1,end) if stalled else (0,-1)
    path.with_suffix('.bin.window').write_text('%s %s'%span)
    rows=engine.run((SLIM,p,OFF,12.5,8),trace=path)
    assert len(expected)==len(rows)
    for t,ref in zip(rows,expected):
        assert t.keys()==ref.keys()
        diffs=[(k,str(t[k]),ref[k]) for k in t if str(t[k])!=ref[k]]
        assert not diffs,(p['pill'],p['seed'],t['turn'],diffs)
    d=np.fromfile(path,dtype=np.float64).reshape(-1,len(FIELDS))
    assert np.isfinite(d).all() and np.all(d[:,0]==np.round(d[:,0]))
    rows=[{k:r[k] for k in ('pill','seed','turn','signature','status','drops','clean','seat','exited','feed_ms','feed_peak_N','pinch_ms','peak_opposed_N','startup_ms','closure_s','end_s')}|dict(verified_fields=len(r)) for r in rows]
    return rows,d

def main():
    trials=read_archive()
    engine.walls(SLIM,'H24')
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    dest=HERE/f'traces_{stamp}.npz'
    assert not dest.exists()
    started=time.monotonic()
    with TemporaryDirectory(dir=HERE) as folder, ThreadPoolExecutor(4) as pool:
        tmp=Path(folder)
        compile_sensor(tmp)
        arrays={'fields':np.array(FIELDS)}
        with (HERE/f'replay_{stamp}.csv').open('x',newline='') as f:
            for i,(rows,d) in enumerate(pool.map(replay,[(tmp,p,r) for p,r in trials])):
                if not i:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
                w.writerows(rows);f.flush()
                key=f"{rows[0]['pill']}_{rows[0]['seed']}"
                arrays[key]=d
                print(i+1,key,len(rows),len(d),round(time.monotonic()-started,1),flush=True)
        with dest.open('xb') as out:np.savez_compressed(out,**arrays)
if __name__=='__main__':main()
