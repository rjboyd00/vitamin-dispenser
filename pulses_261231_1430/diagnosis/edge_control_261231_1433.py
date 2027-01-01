"""Four stall counterfactuals. Change only overlapping fixture contacts after the recorded closure."""
from probe_261231_1431 import *
DECL=r"""
    int filterAfter=0,stopStep=0,skippedStatic=0,skippedRotor=0;
    struct Unique {int step=-1,wall=-1; V c,n;};
    vector<Unique> contacts[32][2];
    ofstream snapshots;
    int underTorque=0;
    double startingAngle=0,driveSum=0,firstAngle=0;
"""
DROP=r"""
        if(it>filterAfter && !pair && !group){
            auto &prev=contacts[i][rot];
            if(!prev.empty()&&prev[0].step!=it)prev.clear();
            for(auto &q:prev)if(id!=q.wall && sq(hit.p-q.c)<1e-8 && sq(n-q.n)<1e-8){
                if(rot)skippedRotor++;else skippedStatic++;
                return;
            }
            prev.push_back({it,id,hit.p,n});
        }
"""
REPORT=r"""
        if(it==filterAfter){firstAngle=theta;}
        if(it==stopStep-16000)startingAngle=theta;
        if(it>stopStep-16000&&it<=stopStep){
            underTorque+=drive>=.9*p.limit;
            driveSum+=drive*1e-6;
        }
        if(it==filterAfter||it==stopStep){
            for(int i=0;i<p.n;i++)if(!b[i].out){
                auto&a=b[i];
                double y=p.h*abs(a.u.y)+p.r;
                snapshots<<(it==filterAfter?"closure":"reference_stop")<<','<<it<<','<<i<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z
                  <<','<<a.u.x<<','<<a.u.y<<','<<a.u.z<<','<<a.x.y+y-p.lipY<<','<<a.x.y-y-p.lipY<<','<<yaw(a.u)<<','<<pitch(a.u)
                  <<','<<theta*180/pi<<','<<(theta-firstAngle)*180/pi<<','<<(theta-startingAngle)*180/pi<<','<<underTorque/16000.
                  <<','<<driveSum/16000.<<','<<skippedStatic<<','<<skippedRotor<<endl;
            }
        }
"""
def build_fold(tmp):
    header=(SRC/'feed_contacts_261230_1531.hpp').read_text()
    header='#include <fstream>\n'+patch(header,'struct ContactModel {','struct ContactModel {'+DECL)
    header=patch(header,'if(fn<=0)return;','if(fn<=0)return;'+DROP)
    (tmp/'feed_contacts_261230_1531.hpp').write_text(header)
    code=(SRC/'validation_261231_1232.cpp').read_text()
    code=patch(code,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','''rig.snapshots.open(argv[1]);rig.snapshots<<setprecision(13);
        ifstream schedule(string(argv[1])+".window");
        if(!(schedule>>rig.filterAfter>>rig.stopStep)||!rig.snapshots)throw runtime_error("schedule missing");''')
    code=patch(code,'measure();',REPORT+'measure();')
    (tmp/'control.cpp').write_text(code)
    engine.BIN=tmp/'control'
    subprocess.run(['c++','-std=c++17','-O3','-I',str(SRC),str(tmp/'control.cpp'),'-o',str(engine.BIN)],check=True)
def run(args):
    tmp,p,refs=args
    old=refs[-1]
    turn=int(old['turn'])
    path=tmp/f"{p['pill']}_{p['seed']}.csv"
    path.with_suffix('.csv.window').write_text(f"{round(float(old['closure_s'])/DT)} {round(float(old['end_s'])/DT)}")
    trial=engine.run((SLIM,p,OFF,12.5,8),trace=path)
    for t,ref in zip(trial[:turn-1],refs[:-1]):
        assert all(str(v)==ref[k] for k,v in t.items())
    t=trial[turn-1]
    for k in ('turn','start_s','closure_s','seat','lead','x','y','z','deck_id','tip','tx','ty','tz','plan','elev','range_mm','net_mm','advance','on_stair'):
        assert str(t[k])==old[k],k
    tag={k:old[k] for k in ('pill','seed','turn')}
    report=tag|{s+'_'+k:r[k]for s,r in [('original',old),('filtered',t)]for k in ('status','end_s','drops','peak_opposed_N','pinch_ms','rotor_mm','peak_mm')}
    keys='stage step id x y z ux uy uz tip_mm tail_mm yaw_deg pitch_deg angle_deg from_closure_deg last_200ms_deg torque_limited_fraction mean_drive_Nmm static_omissions rotor_omissions'.split()
    with path.open() as f:pos=[tag|r for r in csv.DictReader(f,fieldnames=keys)]
    assert pos and pos[0]['stage']=='closure'
    if pos[-1]['stage']=='reference_stop':
        for k in keys[-5:]:report[k]=pos[-1][k]
    return report,pos
def save(rows,path):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def main():
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    engine.walls(SLIM,'H24')
    stalls=[(p,t)for p,t in read_archive()if t[-1]['status']=='stall']
    assert len(stalls)==4
    with TemporaryDirectory(dir=HERE) as directory,ThreadPoolExecutor(4) as pool:
        tmp=Path(directory)
        build_fold(tmp)
        results=list(pool.map(run,[(tmp,p,t)for p,t in stalls]))
    save([r for r,pos in results],HERE/f'edge_check_{stamp}.csv')
    save([a for r,pos in results for a in pos],HERE/f'closure_poses_{stamp}.csv')
    for r,pos in results:print(r)
if __name__=='__main__':main()
