"""Trace neck transitions and identify the solids supporting retained loads."""
from instrument_261231_0101 import *
KERNEL=r"""
    struct NeckHit{
        int ticks=0,prior=-1;
        V imp;
        double total=0;
        void add(V f,double fn,int it,double dt){
            imp+=f*(dt*.001);total+=fn*dt*.001;
            if(prior!=it){ticks++;prior=it;}
        }
    } support[32][86];
"""
SENSOR=r"""
        turnNumber++;
        for(int i=0;i<p.n;i++){
            for(int j=0;j<86;j++){
                auto &a=support[i][j];
                if(!a.ticks)continue;
                logdata<<turnNumber<<','<<i<<','<<j<<','<<a.ticks<<','<<a.imp.x<<','<<a.imp.y<<','<<a.imp.z<<','<<a.total<<','<<firstFully[i]<<','<<lastAbove[i]<<','<<(b[i].x.z+p.h*abs(b[i].u.z)+p.r)<<endl;
            }
            logdata<<turnNumber<<','<<i<<",-1,0,0,0,0,0,"<<firstFully[i]<<','<<lastAbove[i]<<','<<(b[i].x.z+p.h*abs(b[i].u.z)+p.r)<<endl;
        }
"""
def compile_neck(tmp):
    kernel=(OLD/'source/feed_contacts_261230_1531.hpp').read_text()
    kernel=patch(kernel,'struct ContactModel {','struct ContactModel {'+KERNEL)
    kernel=patch(kernel,'a.F+=f;a.T+=cross(arm,f)+torqueR;', '''a.F+=f;a.T+=cross(arm,f)+torqueR;
        if(watching){
            if(pair){
                support[i][54+j].add(f,fn,it,p.dt);
                support[j][54+i].add(f*(-1),fn,it,p.dt);
            }else if(id<54)support[i][id].add(f,fn,it,p.dt);
        }''')
    driver=(OLD/'source/drive_261230_1531.cpp').read_text()
    driver=patch(driver,'ofstream trace;', 'ofstream trace,logdata;int turnNumber=0;double firstFully[32]={},lastAbove[32]={};')
    driver=patch(driver,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','rig.logdata.open(argv[1]);rig.logdata<<setprecision(14);')
    driver=patch(driver,'if(watching){','''if(a.x.z+p.h*abs(a.u.z)+p.r<88){
                if(!firstFully[i])firstFully[i]=it*p.dt;
            }else lastAbove[i]=it*p.dt;
            if(watching){''')
    driver=patch(driver,'watching=true;', 'for(auto &x:support)for(auto &y:x)y=NeckHit{};watching=true;')
    driver=patch(driver,'watching=false;','watching=false;'+SENSOR)
    (tmp/'feed_contacts_261230_1531.hpp').write_text(kernel)
    cpp=tmp/'support.cpp'
    cpp.write_text(driver)
    engine.BIN=tmp/'support'
    subprocess.run(['c++','-std=c++17','-O3',str(cpp),'-o',str(engine.BIN)],check=True)
def check(args):
    tmp,p,expected=args
    path=tmp/f"{p['seed']}_{p['pill']}.csv"
    trial=engine.run((PRIMARY,p,OFF,12.5,5),trace=path)
    assert len(trial)==len(expected)
    for row,saved in zip(trial,expected):assert all(str(v)==saved[k] for k,v in row.items())
    tags={s['id']:s['role'] for s in engine.shape(PRIMARY,p['drum']) if s['id']<54}
    with path.open() as f:
        lines=list(csv.DictReader(f,fieldnames='turn id other ticks jx jy jz normal first_fully_below_s last_above_s top_mm'.split()))
    for r in lines:
        j=int(r['other'])
        r['role']='crossing' if j<0 else tags[j] if j<54 else 'pair'
        r.update({k:p[k] for k in ('drum','pill','seed','mass')})
        r['closure_s']=trial[int(r['turn'])-1]['closure_s']
    return lines
def main():
    with ARCHIVED.open() as f:db=list(csv.DictReader(f))
    expected=defaultdict(list)
    for t in db:
        if t['design']==PRIMARY and t['case']==OFF:expected[t['signature']].append(t)
    with max(HERE.glob('contacts*csv')).open() as f:
        raw=list(csv.DictReader(f))
    selected={(r['pill'],int(r['seed'])) for r in raw if r['turn']=='1' and float(r['z'])+abs(float(r['uz']))*(float(r['length'])-float(r['diameter']))/2+float(r['diameter'])/2>=88}
    assert len(raw)>3350
    packs=sorted([p for p in CHECK if (p['pill'],p['seed']) in selected],key=lambda p:p['drum']=='H22')
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with TemporaryDirectory(dir=HERE) as tmp,ThreadPoolExecutor(2) as pool:
        compile_neck(Path(tmp))
        with (HERE/f'bottle_{stamp}.csv').open('x',newline='') as f:
            for i,rows in enumerate(pool.map(check,[(Path(tmp),p,expected[p['signature']]) for p in packs])):
                if i==0:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
                w.writerows(rows);f.flush()
                print(i+1,packs[i]['pill'],packs[i]['seed'],flush=True)
if __name__=='__main__':main()
