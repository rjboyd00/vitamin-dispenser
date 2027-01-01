"""Reproduce two runs with extra force counters. No production files are edited."""
from pathlib import Path
import sys, os, tempfile, subprocess, json, csv
import numpy as np
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.path.insert(0,str(SRC))
import feed_261230_1530 as engine

COUNTERS=r"""
    struct Contact {
        int i,j,id,group; double fn,penetration; V point,normal,f;
    };
    struct Acc {
        double first=-1,last=-1,maxN=0,forward=0,up=0,back=0,down=0,duration=0,maxZ=-1e6,minZ=1e6;
        int it_prev=-1;
        void add(int it,double dt,V f,double n,V x){
            if(first<0)first=(it-1)*dt;
            last=(it-1)*dt;
            if(it_prev!=it)duration+=dt;
            it_prev=it;maxN=max(maxN,n*1e-6);
            forward+=max(0.,f.y)*dt*1e-3;back+=max(0.,-f.y)*dt*1e-3;
            up+=max(0.,f.z)*dt*1e-3;down+=max(0.,-f.z)*dt*1e-3;
            minZ=min(minZ,x.z);maxZ=max(maxZ,x.z);
        }
    };
    Acc counters[32][7][2]{};
    bool arrived[32]={};
    double firstLip[32]{},maxPad=0;
    vector<Contact> events;
    string outDir=getenv("OUTPATH");
    int target=atoi(getenv("EXACT_STEP"));
    void observe(int i,int cat,V f,double n){
        if(!arrived[i])counters[i][cat][0].add(it,p.dt,f,n,b[i].x);
        counters[i][cat][1].add(it,p.dt,f,n,b[i].x);
    }
    void snapshot(){
        ofstream s(outDir+"/peak.dat");s<<setprecision(16);
        s<<it<<" "<<(it-1)*p.dt<<" "<<theta;
        for(auto &a:b)s<<" "<<a.x.x<<" "<<a.x.y<<" "<<a.x.z<<" "<<a.u.x<<" "<<a.u.y<<" "<<a.u.z;
        for(int j=1;j<=4;j++)s<<" "<<pos[j].y<<" "<<pos[j].z;
        s<<'\n';
        for(auto &c:events)s<<c.i<<" "<<c.j<<" "<<c.id<<" "<<c.group<<" "<<c.fn*1e-6<<" "<<c.penetration
            <<" "<<c.point.x<<" "<<c.point.y<<" "<<c.point.z<<" "<<c.normal.x<<" "<<c.normal.y<<" "<<c.normal.z
            <<" "<<c.f.x*1e-6<<" "<<c.f.y*1e-6<<" "<<c.f.z*1e-6<<'\n';
    }
    void flush_stats(){
        ofstream s(outDir+"/summary.csv");s<<setprecision(16);
        for(int i=0;i<p.n;++i)for(int j=0;j<7;j++)for(int k=0;k<2;k++){
            auto &a=counters[i][j][k];
            s<<i<<','<<j<<','<<k<<','<<firstLip[i]<<','<<a.first<<','<<a.last<<','<<a.duration*1e3<<','<<a.maxN<<','
             <<a.forward<<','<<a.back<<','<<a.up<<','<<a.down<<','<<(a.first>=0?a.minZ:0)<<','<<(a.first>=0?a.maxZ:0)<<'\n';
        }
    }
"""
ACTIONS=r"""
        events.push_back({i,pair?j:-1,id,group,fn,hit.overlap,hit.p,n,f});
        int cls=pair?0:group?1:zone==1?2:zone==2?3:zone==3?4:rot?5:6;
        observe(i,cls,f,fn);
        if(pair)observe(j,0,f*(-1.),fn);
"""
CHECK=r"""
        bool capture=it==target;
        for(auto &c:events)if(c.group && (it-1)*p.dt>=.48 && c.fn>maxPad){
            maxPad=c.fn;if(!target)capture=true;
        }
        if(capture)snapshot();
"""
def inject(text,token,extra,before=False):
    assert text.count(token)==1, token
    return text.replace(token,(extra+token if before else token+extra))
def build(d):
    kernel='feed_contacts_261230_1531.hpp'
    h=(SRC/kernel).read_text()
    h='#include <fstream>\n#include <iomanip>\n#include <cstdlib>\n'+h
    h=inject(h,'struct ContactModel {',COUNTERS)
    h=inject(h,'V normal=n*fn,f=normal-tang;',ACTIONS)
    h=inject(h,'++it;torque=motor;',r"""
        events.clear();
        for(int i=0;i<p.n;i++)if(!arrived[i] && b[i].x.y>=p.lipY){arrived[i]=true;firstLip[i]=(it-1)*p.dt;}
    """)
    h=inject(h,'for(auto& a:b){\n            if(a.out)continue;\n            double v=a.opposing',CHECK,True)
    (d/kernel).write_text(h)
    t=inject((SRC/'drive_261230_1531.cpp').read_text(),'else rig.dispense();','rig.flush_stats();')
    (d/'diagnostic.cpp').write_text(t)
    binfile=d/'measured'
    subprocess.run(['c++','-std=c++17','-O3',str(d/'diagnostic.cpp'),'-o',str(binfile)],check=True)
    return binfile
def run():
    pack,=[p for p in engine.ARCHIVE if p['pill']=='BK1' and p['seed']==120606]
    expected={}
    for name in ['selection_261230_1534.csv','headroom_261230_1535.csv']:
        with (HERE/name).open() as f:
            for x in csv.DictReader(f):expected[x['design'],int(x['turn'])]=x
    prev=engine.BIN
    results=[]
    stamp=engine.stamp()
    states={}
    try:
        with tempfile.TemporaryDirectory(dir=HERE) as scratch:
            d=Path(scratch)
            engine.BIN=build(d)
            os.environ['OUTPATH']=str(d)
            ref=0
            for case in ['orbit','free55']:
                os.environ['EXACT_STEP']=str(ref)
                tfile=d/'trace.csv'
                rows=engine.run((case,pack,'low23',12.5,2),tfile)
                for r in rows:
                    old=expected[case,r['turn']]
                    assert {k:str(v) for k,v in r.items()}==old
                print(case,'all fields matched',flush=True)
                st=np.loadtxt(d/'peak.dat',max_rows=1)
                forces=np.loadtxt(d/'peak.dat',skiprows=1)
                if not ref:
                    ref=int(st[0])
                    assert abs(max(x['pad_peak_N'] for x in rows)-forces[forces[:,3]>0,4].max())<1e-7
                assert st[0]==ref
                tr=np.loadtxt(tfile,delimiter=',')
                states[case+'_pose']=st[1:]
                states[case+'_loads']=forces
                states[case+'_trace']=tr
                states[case+'_meta']=json.dumps(dict(solids=engine.shape(case,pack['drum']),config=engine.DATA['configs'][engine.BASE][pack['pill']]),default=lambda x:x.tolist())
                print('snapshot time',st[1],flush=True)
                with (d/'summary.csv').open() as f:
                    for v in csv.reader(f):
                        src=['other_capsules','steps','static_bed_and_outriggers','exit_lip','cover','drum','other_hardware'][int(v[1])]
                        results.append([case,v[0],src,['before_first_lip','whole_replay'][int(v[2])],*v[3:]])
    finally:engine.BIN=prev
    out=HERE/f'contact_history_{stamp}.csv'
    with out.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow('case id source window lip_s first_s last_s contact_ms peak_N forward_mNs backward_mNs upward_mNs downward_mNs low_z_mm high_z_mm'.split())
        w.writerows(results)
    with (HERE/f'peak_{stamp}.npz').open('xb') as f:np.savez_compressed(f,**states)
    print(out)
if __name__=='__main__':run()
