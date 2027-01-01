"""A three-pile case study. Replay archived five-command misses and measure lead contacts."""
from pathlib import Path
import csv, io, json, subprocess, sys, tempfile
from collections import defaultdict
from datetime import datetime
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.path.insert(0,str(SRC))
sys.dont_write_bytecode=True
import model_261230_1440 as model
from model_261230_1440 import DATA,Setting,run
BASE='G140-L04'
WINDOW=.17
SAMPLES=[(120603,'BC1','all_smooth'),(120607,'BJ1','all_smooth'),(120606,'BK1','low23')]
DECL=r'''
    struct Load {
        V normal{},net{};
        double total=0,peak=0;
        int stamp=0,nsteps=0;
        void add(int tick,V normalF,V force,double fn){
            if(tick!=stamp){stamp=tick;nsteps++;}
            normal+=normalF;net+=force;total+=fn;peak=max(peak,fn);
        }
    };
    struct Snapshot {
        V lo{1e8,1e8,1e8},hi{-1e8,-1e8,-1e8};
        map<int,Load> contacts;
        void update(V x){
            lo={min(x.x,lo.x),min(x.y,lo.y),min(x.z,lo.z)};
            hi={max(x.x,hi.x),max(x.y,hi.y),max(x.z,hi.z)};
        }
    };
    Snapshot measure[32];
    int times[5]={},windowTicks=0,which=0;
    bool observing()const{return which<p.nt && it<=times[which] && it>times[which]-windowTicks;}
    void logForce(int i,int j,int key,V normal,V f,double magnitude){
        if(!observing())return;
        bool pair=j<p.n;
        int ref=pair?-1-j:walls[(key-p.n)/3].id;
        measure[i].contacts[ref].add(it,normal,f,magnitude);
        if(pair)measure[j].contacts[-1-i].add(it,normal*(-1.),f*(-1.),magnitude);
    }
    void inspect(){
        if(!observing())return;
        for(int i=0;i<p.n;i++)measure[i].update(b[i].x);
        if(it!=times[which])return;
        int lead=-1;double furthest=-1e8;
        for(int i=0;i<p.n;i++){
            const auto &a=b[i];
            if(a.out)continue;
            double nose=a.x.y+p.h*abs(a.u.y)+p.r;
            if(nose>furthest){furthest=nose;lead=i;}
        }
        auto &a=b[lead];
        const auto &s=measure[lead];
        double fconv=1.e-6/windowTicks;
        cerr<<setprecision(12);
        auto vec=[](V v){cerr<<','<<v.x<<','<<v.y<<','<<v.z;};
        cerr<<"lead,"<<which+1<<','<<lead;
        vec(a.x); vec(a.u); vec(s.hi-s.lo);
        cerr<<','<<furthest<<','<<furthest-p.lipY<<','<<atan2(abs(a.u.x),abs(a.u.y))*180/M_PI<<','<<asin(abs(a.u.z))*180/M_PI<<'\n';
        for(auto &p:s.contacts){
            const auto &m=p.second;
            cerr<<"load,"<<which+1<<','<<lead<<','<<p.first<<','<<double(m.nsteps)/windowTicks<<','<<m.total*fconv<<','<<m.peak*1.e-6;
            vec(m.normal*fconv);vec(m.net*fconv);
            cerr<<'\n';
        }
        which++;
        for(auto &x:measure)x=Snapshot{};
    }
'''
def inject(s,key,extra):
    assert s.count(key)==1
    return s.replace(key,key+extra)
def compile_probe(tmp):
    h='contacts_261230_1440.hpp'
    a=(SRC/h).read_text()
    a=inject(a,'struct ContactModel {',DECL)
    a=inject(a,'V normal=n*fn,f=normal-tang;','logForce(i,j,key,normal,f,fn);')
    (tmp/h).write_text('#include <map>\n#include <iomanip>\n'+a)
    b=(SRC/'rig_261230_1440.cpp').read_text()
    b=inject(b,'cin>>span>>seat>>ramp;', 'cin>>windowTicks;for(int j=0;j<p.nt;j++)cin>>times[j];')
    b=inject(b,'integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);','inspect();')
    f=tmp/'probe.cpp';f.write_text(b)
    app=tmp/'probe'
    subprocess.run(['c++','-std=c++17','-O3',str(f),'-o',str(app)],check=True)
    return app

def inspect(app,seed,pill,case):
    archive=HERE.parent/'input'
    with (archive/'extended_261230_1447.csv').open() as f:
        saved=[r for r in csv.DictReader(f) if (int(r['seed']),r['pill'],r['case'])==(seed,pill,case)]
    assert len(saved)==5 and all(r['status']=='complete' and r['drops']=='0' for r in saved)
    pack,=[x for x in json.loads((archive/'extended_261230_1443.json').read_text())['packs']
           if x['seed']==seed and x['pill']==pill]
    g=DATA['geometries'][BASE][pack['drum']]
    roles={s['id']:s['role'] for s in g['static']+g['rotor']}
    fields={k: (float if k=='us' else type(v))(saved[0][k]) for k,v in vars(Setting()).items()}
    law=Setting(**fields)
    dt=law.us*1e-6
    steps=[round(float(r['closure_s'])/dt) for r in saved]
    samples=[]
    def observed(content,trace=None):
        content+=model.text([round(WINDOW/dt),*steps])
        proc=subprocess.run([str(app)],input=content,text=True,capture_output=True,check=True)
        samples.extend(csv.reader(io.StringIO(proc.stderr)))
        return list(csv.DictReader(io.StringIO(proc.stdout)))
    old=model.invoke
    try:
        model.invoke=observed
        rows=run((BASE,pack,case,law))
    finally:
        model.invoke=old
    for r,a in zip(rows,saved,strict=True):
        assert all(str(r[k])==a[k] or k in fields and k!='zones' and r[k]==float(a[k]) for k in r)
    headers={
        'lead':'turn particle x y z ux uy uz x_range_mm y_range_mm z_range_mm nose_y_mm past_lip_mm yaw_deg abs_pitch_deg',
        'load':'turn particle partner fraction mean_N peak_single_N mean_normal_X_N mean_normal_Y_N mean_normal_Z_N mean_X_N mean_Y_N mean_Z_N'}
    out=defaultdict(list)
    for kind,*s in samples:
        rec=dict(zip(headers[kind].split(),s,strict=True))
        if kind=='load':
            idx=int(rec['partner'])
            rec['role']=roles[idx] if idx>=0 else f'capsule_{-idx-1}'
        out[kind].append(dict(pill=pill,seed=seed,case=case,**rec))
    assert len(out['lead'])==5
    return out

if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=defaultdict(list)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        app=compile_probe(Path(tmp))
        for seed,pill,case in SAMPLES:
            records=inspect(app,seed,pill,case)
            for kind,rs in records.items():out[kind].extend(rs)
            print(pill,case,'matched five archived turns',flush=True)
    for kind,rs in out.items():
        path=HERE/f'{kind}_{stamp}.csv'
        with path.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
        print(path)
