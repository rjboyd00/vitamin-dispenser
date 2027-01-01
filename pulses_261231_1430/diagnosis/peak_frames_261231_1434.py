"""Check capsule chains at the peak of each longest warning and the sharpest load."""
from probe_261231_1431 import *
from edge_control_261231_1433 import save
def episodes(d,turn,metric):
    col=FIELDS.index(metric)
    subset=d[(d[:,1]==int(turn))&(d[:,col]>=.5)]
    runs=[]
    for u in np.unique(subset[:,3]):
        q=subset[subset[:,3]==u]
        v=np.unique(q[:,0])
        for steps in np.split(v,np.flatnonzero(np.diff(v)>1)+1):
            s=q[(q[:,0]>=steps[0])&(q[:,0]<=steps[-1])]
            runs.append((len(steps),s[np.argmax(s[:,col])],s))
    return sorted(runs,key=lambda x:(-x[0],-x[1][col]))
def selected_turns(data):
    for p,refs in read_archive():
        key=f"{p['pill']}_{p['seed']}"
        subset=[r for r in refs if float(r['feed_ms'])>=10 or r['status']=='stall']
        if not subset:continue
        d=data[key]
        turns=[]
        for r in subset:
            mode='u_opposed_N' if float(r['feed_ms'])>=10 else 'v_opposed_N'
            seq=episodes(d,r['turn'],mode)
            longest=seq[0]
            peak=max(seq,key=lambda s:s[1][FIELDS.index(mode)])
            turns.append((r,mode,longest,peak,seq))
        yield p,refs,turns
def build(tmp):
    decl=DECLARATIONS.replace('int turnID=', 'vector<int> tickList;int turnID=')
    decl=decl.replace('if(!window && max(v,u)<.5)return;','if(!window)return;').replace('if(window && a.flags[p.n+1]!=it && max(v,u)<.5)return;','if(!binary_search(tickList.begin(),tickList.end(),it))return;')
    kernel=(SRC/'feed_contacts_261230_1531.hpp').read_text()
    kernel='#include <fstream>\n'+patch(kernel,'struct ContactModel {','struct ContactModel {'+decl)
    kernel=patch(kernel,'a.normal(j,normal,it);',CONTACT+'a.normal(j,normal,it);')
    kernel=patch(kernel,'++it;torque=motor;','++it;torque=motor;for(int k=0;k<p.n;k++)data[k].clear();')
    kernel=patch(kernel,'feedForce=max(feedForce,u);','capture(int(&a-b.data()),v,u,motor);feedForce=max(feedForce,u);')
    (tmp/'feed_contacts_261230_1531.hpp').write_text(kernel)
    src=(SRC/'validation_261231_1232.cpp').read_text()
    src=patch(src,'rig.trace.open(argv[1]);rig.trace<<setprecision(9);','''rig.audit.open(argv[1],ios::binary);
        ifstream schedule(string(argv[1])+".window");int ordered;
        while(schedule>>ordered)rig.tickList.push_back(ordered);
        rig.stallLo=rig.tickList.front();rig.stallHi=rig.tickList.back();''')
    src=patch(src,'if(k)hold(goal+p.initial,.22);','turnID=k+1;if(k)hold(goal+p.initial,.22);')
    src=patch(src,'integrate({0,p.side','timeAfterBurst=t-startBurst;activeAtStart=activeNow;integrate({0,p.side')
    (tmp/'sensors.cpp').write_text(src)
    engine.BIN=tmp/'sensors'
    subprocess.run(['c++','-std=c++17','-O3','-I',str(SRC),str(tmp/'sensors.cpp'),'-o',str(engine.BIN)],check=True)
def run(args):
    tmp,p,refs,turns=args
    path=tmp/f"{p['pill']}_{p['seed']}.bin"
    samples=sorted({int(q[1][0]) for r,mode,longest,peak,seq in turns for q in [longest,peak]})
    path.with_suffix('.bin.window').write_text(' '.join(map(str,samples)))
    actual=engine.run((SLIM,p,OFF,12.5,8),trace=path)
    assert len(actual)==len(refs) and all(all(str(v)==r[k] for k,v in t.items())for t,r in zip(actual,refs))
    raw=np.fromfile(path,dtype=float).reshape(-1,len(FIELDS))
    assert sorted(set(raw[:,0]))==samples
    parts=engine.shape(SLIM,'H24')
    result=[]
    for q in raw:
        row={k:p[k]for k in ('pill','seed')}
        row.update({k:int(v) if i<8 else v for i,(k,v) in enumerate(zip(FIELDS,q)) if k!='phase'})
        row['surface']=parts[row['wall']]['role'] if row['wall']>=0 else 'capsule'
        result.append(row)
    return result
def main():
    engine.walls(SLIM,'H24')
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with np.load(max(HERE.glob('traces*.npz'))) as data,TemporaryDirectory(dir=HERE)as folder,ThreadPoolExecutor(4)as pool:
        tmp=Path(folder);build(tmp)
        rows=[r for seq in pool.map(run,[(tmp,p,refs,turns)for p,refs,turns in selected_turns(data)])for r in seq]
        save(rows,HERE/f'peak_contacts_{stamp}.csv')
if __name__=='__main__':main()
