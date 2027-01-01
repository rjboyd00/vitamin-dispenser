"""In-memory C++ instrumentation for each contact and current body. No production files are edited."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import csv,sys,subprocess,time,math
from datetime import datetime
from collections import defaultdict
HERE=Path(__file__).resolve().parent
OLD=HERE.parent
ARCHIVED=OLD/'check/confirm_261231_0027.csv'
sys.path.insert(0,str(OLD/'source'))
from rails_261231_0101 import PREV as CHECK,REF as PRIMARY,OFF
import feed_261230_1530 as engine

NAMES=['left','right','ledge_l','ledge_r','rear','side_l','side_r','cover','ramp','throat','drum','bottle','pair','misc']
WINDOW=r"""
struct Split {
    // All impulses include tangential force except backward normal (bn) and pressure (fn).
    double pos=0,neg=0,vert=0,bn=0,fn=0;
    int last=-1,hits=0;
    void add(V n,V f,double force,double dt,int it){
        double scale=dt*.001;
        pos+=max(f.y,0.)*scale;neg+=max(-f.y,0.)*scale;
        vert+=f.z*scale;bn+=max(-n.y,0.)*force*scale;fn+=force*scale;
        if(last!=it){hits++;last=it;}
    }
};
struct Probe {
    static constexpr int ncat=14;
    Split contacts[ncat],feature[4],phase[2];
    int bothRails=0,bothSupports=0,unloaded=0,direct=0,total=0,cross=0;
    V x0,u0,v0;
    double pos=0,neg=0,traceMin=1e4,traceMax=-1e4;
    void add(int cat,V n,V f,double fn,double dt,int it,double vy){
        contacts[cat].add(n,f,fn,dt,it);
        if(cat==0||cat==1){
            int k=n.y<-.1 ? 0 : n.y>.1 ? 1 : abs(n.x)>.4 ? 2 : 3;
            feature[k].add(n,f,fn,dt,it);
            phase[vy>0?0:1].add(n,f,fn,dt,it);
        }
    }
    void tick(const Body& a,double dt,int it){
        pos+=max(a.v.y,0.)*dt;
        neg+=max(-a.v.y,0.)*dt;
        traceMin=min(traceMin,a.x.y);traceMax=max(traceMax,a.x.y);
        bool l=contacts[0].last==it,r=contacts[1].last==it;
        bool L=l||contacts[2].last==it,R=r||contacts[3].last==it;
        bothRails+=l&&r;bothSupports+=L&&R;direct+=l||r;
        unloaded+= !L&&!R;
        cross+=abs(a.u.x)>=abs(a.u.y);
        total++;
    }
};
"""
DATA=r"""
        sensorCount++;
        for(int j=0;j<p.n;j++)if(!b[j].out){
            auto &t=b[j];auto &r=sensors[j];
            if(!r.total)continue;
            logdata<<sensorCount<<','<<j<<','<<r.total;
            for(auto v:{r.x0,r.u0,r.v0,t.x,t.u,t.v})logdata<<','<<v.x<<','<<v.y<<','<<v.z;
            for(auto v:{r.pos,r.neg,r.traceMin,r.traceMax})logdata<<','<<v;
            for(auto v:{r.bothRails,r.bothSupports,r.direct,r.unloaded,r.cross})logdata<<','<<v;
            auto save=[&](Split &s){logdata<<','<<s.pos<<','<<s.neg<<','<<s.vert<<','<<s.bn<<','<<s.fn<<','<<s.hits;};
            for(auto &s:r.contacts)save(s);
            for(auto &s:r.feature)save(s);
            for(auto &s:r.phase)save(s);
            logdata<<endl;
        }
"""
def patch(text,needle,value):
    assert text.count(needle)==1,needle
    return text.replace(needle,value)
def compile_solver(tmp):
    kernel=(OLD/'source/feed_contacts_261230_1531.hpp').read_text()
    kernel=patch(kernel,'struct ContactModel {',WINDOW+'\nstruct ContactModel {\n    Probe sensors[32];')
    kernel=patch(kernel,'a.F+=f;a.T+=cross(arm,f)+torqueR;', '''a.F+=f;a.T+=cross(arm,f)+torqueR;
        if(watching){
            int cat=pair ? 12 : rot ? 10 : group ? group-1 :
                id==60?2:id==61?3:id==54?4:id==68?5:id==94?6:
                zone==3?7:zone==2?8:(zone==4||zone==5)?9:id<54?11:13;
            sensors[i].add(cat,n,f,fn,p.dt,it,group?vel[group].y:0.);
            if(pair)sensors[j].add(12,n*(-1),f*(-1),fn,p.dt,it,0.);
        }''')
    driver=(OLD/'source/drive_261230_1531.cpp').read_text()
    driver=patch(driver,'ofstream trace;', 'ofstream trace,logdata;int sensorCount=0;')
    driver=patch(driver,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','rig.logdata.open(argv[1]);rig.logdata<<setprecision(13);')
    driver=patch(driver,'if(watching){','if(watching){sensors[i].tick(a,p.dt,it);')
    driver=patch(driver,'watching=true;', '''for(int j=0;j<p.n;j++){
                auto &r=sensors[j];r=Probe{};r.x0=b[j].x;r.v0=b[j].v;r.u0=b[j].u;
            }
            watching=true;''')
    driver=patch(driver,'watching=false;','watching=false;'+DATA)
    (tmp/'feed_contacts_261230_1531.hpp').write_text(kernel)
    cpp=tmp/'sensor.cpp'
    cpp.write_text(driver)
    engine.BIN=tmp/'sensor'
    subprocess.run(['c++','-std=c++17','-O3',str(cpp),'-o',str(engine.BIN)],check=True)
def headers():
    return ['turn','id','ticks']+[k+i for k in ('start_','start_u','start_v','','u','v') for i in 'xyz']+['forward','reverse','ymin','ymax','both_teeth','both_sides','on_teeth','off_sides','crosswise']+[g+'_'+q for g in NAMES+['riser','pusher','slope','shelf','go','return'] for q in ('pos','neg','z','bn','fn','ticks')]
def replay(args):
    folder,p,expected=args
    path=folder/f"{p['pill']}_{p['seed']}.csv"
    actual=engine.run((PRIMARY,p,OFF,12.5,5),trace=path)
    assert len(actual)==len(expected)
    for r,o in zip(actual,expected):
        bad=[k for k,v in r.items() if str(v)!=o[k]]
        assert not bad,(p['pill'],p['seed'],r['turn'],bad)
    with path.open() as f:lines=list(csv.DictReader(f,fieldnames=headers()))
    assert len(lines)==sum(len(p['q'])-sum(q['drops'] for q in actual[:i]) for i in range(5)) and all(int(r['ticks'])==44800 for r in lines)
    for t in lines:
        r=actual[int(t['turn'])-1]
        t.update({k:p[k] for k in ('pill','seed','drum','diameter','length','mass')})
        t.update({k:r[k] for k in ('drops','exited','seat','clean','feed_ms','pinch_ms')})
        # Check total force integrated in feed and vertical directions.
        for axis in ('y','z'):
            I=sum(float(t[k+'_z']) if axis=='z' else float(t[k+'_pos'])-float(t[k+'_neg']) for k in NAMES)
            M=p['mass']*.001*(float(t['v'+axis])-float(t['start_v'+axis]))
            if axis=='z':M+=p['mass']*9.81*.56
            assert abs(I-M)<1e-7,(I,M)
        assert abs(float(t['forward'])-float(t['reverse'])-float(t['y'])+float(t['start_y']))<1e-7
    return lines
def main():
    with ARCHIVED.open() as f:db=list(csv.DictReader(f))
    expected=defaultdict(list)
    for t in db:
        if t['design']==PRIMARY and t['case']==OFF:expected[t['signature']].append(t)
    packs=sorted(CHECK,key=lambda p:(p['drum']=='H22',not any(t['drops']=='0' for t in expected[p['signature']])))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with TemporaryDirectory(dir=HERE) as tmp,ThreadPoolExecutor(2) as pool:
        compile_solver(Path(tmp))
        with (HERE/f'contacts_{stamp}.csv').open('x',newline='') as f:
            start=time.monotonic()
            for i,rows in enumerate(pool.map(replay,[(Path(tmp),p,expected[p['signature']]) for p in packs])):
                if i==0:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
                w.writerows(rows);f.flush()
                p=packs[i]
                print(i+1,p['pill'],p['seed'],round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':main()
