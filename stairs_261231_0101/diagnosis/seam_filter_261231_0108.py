"""Model sensitivity check for duplicate forces at the shoulder–neck interface."""
from instrument_261231_0101 import *
STORE=r"""
    struct Reference {
        V position,normal;
        int step=-1;
    } seamContacts[32][32][3];
    long long suppressed=0;
"""
FILTER=r"""
        // Only filter a positive-load contact from a different solid in the
        // same neck-to-shoulder sector at this step, with a near-identical
        // point and unit normal. First contact in the ordinary order wins.
        if(!pair&&!rot&&id>=0&&id<48&&id%3<2){
            int idx=(id/3)*2+id%3;
            for(const auto& earlier:seamContacts[i][idx^1]){
                if(earlier.step==it && sq(earlier.position-hit.p)<1e-8 && sq(earlier.normal-n)<1e-8){
                    suppressed++;
                    return;
                }
            }
            seamContacts[i][idx][hit.key]={hit.p,n,it};
        }
"""
SENSOR=r"""
        int freeBodies=0,crossed=0,leadFree=-1;
        double leading=-1e5;
        for(int id=0;id<p.n;id++){
            auto &a=b[id];
            if(a.out || a.x.z+p.h*abs(a.u.z)+p.r<88){
                crossed++;
                if(a.out)continue;
                freeBodies++;
                double tip=a.x.y+p.h*abs(a.u.y)+p.r-p.lipY;
                if(tip>leading){leading=tip;leadFree=id;}
            }
        }
        logdata<<++windowID<<','<<suppressed<<','<<crossed<<','<<freeBodies<<','<<leadFree<<','<<leading<<endl;
"""
def compile_filtered(tmp):
    kernel=(OLD/'source/feed_contacts_261230_1531.hpp').read_text()
    kernel=patch(kernel,'struct ContactModel {','struct ContactModel {'+STORE)
    kernel=patch(kernel,'if(fn<=0)return;', 'if(fn<=0)return;'+FILTER)
    driver=(OLD/'source/drive_261230_1531.cpp').read_text()
    driver=patch(driver,'ofstream trace;', 'ofstream trace,logdata;int windowID=0;')
    driver=patch(driver,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','rig.logdata.open(argv[1]);rig.logdata<<setprecision(14);')
    driver=patch(driver,'watching=false;','watching=false;'+SENSOR)
    (tmp/'feed_contacts_261230_1531.hpp').write_text(kernel)
    cpp=tmp/'dedup.cpp'
    cpp.write_text(driver)
    engine.BIN=tmp/'dedup'
    subprocess.run(['c++','-std=c++17','-O3',str(cpp),'-o',str(engine.BIN)],check=True)
def check(args):
    tmp,p,expected=args
    path=tmp/f"{p['seed']}_{p['pill']}.csv"
    trial=engine.run((PRIMARY,p,OFF,12.5,5),trace=path)
    with path.open() as f:lines=list(csv.DictReader(f,fieldnames='turn skipped_so_far through_or_exited below id tip_mm'.split()))
    assert len(trial)==len(lines)
    for row,saved,obs in zip(trial,expected,lines):
        assert int(obs['turn'])==row['turn']
        if not int(obs['skipped_so_far']) and row['turn']==1:
            for k in ('lead','x','y','z','advance','yaw','pitch','overlip','seat'):assert str(row[k])==saved[k],k
        row['baseline_drops']=saved['drops']
        row['baseline_clean']=saved['clean']
        row.update({k:v for k,v in obs.items() if k!='turn'})
    return trial
def main():
    with ARCHIVED.open() as f:db=list(csv.DictReader(f))
    expected=defaultdict(list)
    for t in db:
        if t['design']==PRIMARY and t['case']==OFF:expected[t['signature']].append(t)
    packs=[p for p in CHECK if p['drum']=='H24']
    assert len(packs)==24
    engine.walls(PRIMARY,'H24')
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with TemporaryDirectory(dir=HERE) as tmp,ThreadPoolExecutor(4) as pool:
        compile_filtered(Path(tmp))
        with (HERE/f'filtered_{stamp}.csv').open('x',newline='') as f:
            for i,rows in enumerate(pool.map(check,[(Path(tmp),p,expected[p['signature']]) for p in packs])):
                if i==0:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
                w.writerows(rows);f.flush()
                print(i+1,packs[i]['pill'],packs[i]['seed'],rows[0]['through_or_exited'],sum(q['drops']for q in rows),flush=True)
if __name__=='__main__':main()
