"""Collect overlapping contact points at the common neck-shoulder edge, without altering dynamics."""
from instrument_261231_0101 import *
PROBE=r"""
    struct Seen{
        V point,normal;
        int step=-1;
        double z=0;
    } keep[32][32];
    struct Edge {
        int ticks=0,previous=-1;
        double maxdp=0,maxdn=0,both_z=0;
        V pos;
    } edgeMonitor[32][16];
"""
OBSERVE=r"""
        if(watching&&!pair&&!rot&&id>=0&&id<48&&id%3<2){
            int sector=id/3,idx=sector*2+id%3;
            auto& q=keep[i][idx^1];
            auto& both=edgeMonitor[i][sector];
            if(q.step==it && both.previous!=it && sq(q.point-hit.p)<1e-8 && sq(q.normal-n)<1e-8){
                both.ticks++;
                both.previous=it;
                both.maxdp=max(both.maxdp,sqrt(sq(q.point-hit.p)));
                both.maxdn=max(both.maxdn,sqrt(sq(q.normal-n)));
                both.both_z+=(q.z+f.z)*p.dt*.001;
                both.pos=hit.p;
            }
            keep[i][idx]={hit.p,n,it,f.z};
        }
"""
SAVE=r"""
        windowID++;
        for(int i=0;i<p.n;i++)for(int s=0;s<16;s++){
            auto &e=edgeMonitor[i][s];
            if(e.ticks){
                logdata<<windowID<<','<<i<<','<<s<<','<<e.ticks<<','<<e.maxdp<<','<<e.maxdn<<','<<e.both_z<<','<<e.pos.x<<','<<e.pos.y<<','<<e.pos.z<<endl;
            }
            e=Edge{};
        }
"""
def compile_edges(tmp):
    kernel=(OLD/'source/feed_contacts_261230_1531.hpp').read_text()
    kernel=patch(kernel,'struct ContactModel {','struct ContactModel {'+PROBE)
    kernel=patch(kernel,'a.F+=f;a.T+=cross(arm,f)+torqueR;', 'a.F+=f;a.T+=cross(arm,f)+torqueR;'+OBSERVE)
    driver=(OLD/'source/drive_261230_1531.cpp').read_text()
    driver=patch(driver,'ofstream trace;', 'ofstream trace,logdata;int windowID=0;')
    driver=patch(driver,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','rig.logdata.open(argv[1]);rig.logdata<<setprecision(14);')
    driver=patch(driver,'watching=false;','watching=false;'+SAVE)
    (tmp/'feed_contacts_261230_1531.hpp').write_text(kernel)
    cpp=tmp/'edges.cpp'
    cpp.write_text(driver)
    engine.BIN=tmp/'edges'
    subprocess.run(['c++','-std=c++17','-O3',str(cpp),'-o',str(engine.BIN)],check=True)
def check(args):
    tmp,p,expected=args
    path=tmp/f"{p['seed']}_{p['pill']}.csv"
    trial=engine.run((PRIMARY,p,OFF,12.5,5),trace=path)
    assert len(trial)==len(expected)
    for row,saved in zip(trial,expected):assert all(str(v)==saved[k] for k,v in row.items())
    with path.open() as f:
        lines=list(csv.DictReader(f,fieldnames='turn id sector ticks max_point_distance_mm max_normal_distance both_z x y z'.split()))
    for r in lines:r.update({k:p[k] for k in ('drum','pill','seed','mass')})
    return lines
def main():
    with ARCHIVED.open() as f:db=list(csv.DictReader(f))
    expected=defaultdict(list)
    for t in db:
        if t['design']==PRIMARY and t['case']==OFF:expected[t['signature']].append(t)
    with max(HERE.glob('bottle*csv')).open() as f:
        selected={(r['pill'],int(r['seed'])) for r in csv.DictReader(f)}
    packs=sorted([p for p in CHECK if (p['pill'],p['seed']) in selected],key=lambda p:p['drum']=='H22')
    assert len(packs)==10
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with TemporaryDirectory(dir=HERE) as tmp,ThreadPoolExecutor(2) as pool:
        compile_edges(Path(tmp))
        with (HERE/f'edges_{stamp}.csv').open('x',newline='') as f:
            w=None
            for i,rows in enumerate(pool.map(check,[(Path(tmp),p,expected[p['signature']]) for p in packs])):
                if not w and rows:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
                if rows:w.writerows(rows);f.flush()
                print(i+1,packs[i]['pill'],packs[i]['seed'],len(rows),flush=True)
if __name__=='__main__':main()
