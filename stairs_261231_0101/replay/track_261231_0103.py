"""Reproduce one matched comparison, log five-millisecond poses, and check every archived field."""
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib,sys,argparse
from datetime import datetime
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.path.insert(0,str(SRC))
import feed_261230_1530 as solver
from rails_261231_0101 import *

def once(text,a,b):
    assert text.count(a)==1,a
    return text.replace(a,b)

def sensor(tmp):
    # Displacement sums are integrated at the velocity used for each position update.
    # Count distinct integration steps touching the moving teeth and fixed ledges.
    h=(SRC/'feed_contacts_261230_1531.hpp').read_text()
    h=once(h,'struct ContactModel {','''struct ContactModel {
        struct Track {int teeth=-1, ledges=-1, moveSteps=0, fixedSteps=0;double go=0,back=0;};
        Track track[32];''')
    h=once(h,'if(fn<=0)return;','''if(fn<=0)return;
        if(!pair && (id==60||id==61)){
            if(group) track[i].teeth=it;
            else track[i].ledges=it;
        }''')
    s=(SRC/'advance_261231_0101.cpp').read_text()
    s=once(s,'void record(){','void record(bool extra=false){')
    s=once(s,'|| it%int(round(.005/p.dt))','|| (!extra && it%int(round(.005/p.dt)))')
    s=once(s,"        trace<<'\\n';","""        for(int i=0;i<p.n;++i){
            auto &q=track[i];trace<<','<<q.go<<','<<q.back<<','<<q.moveSteps<<','<<q.fixedSteps;
        }
        trace<<'\\n';""")
    s=once(s,'if(trace.is_open())offsets(it*p.dt);','''if(trace.is_open())offsets(it*p.dt);
        for(int i=0;i<p.n;++i){
            auto& q=track[i];auto& a=b[i];if(a.out)continue;
            q.go+=max(0.,p.dt*a.v.y);q.back+=max(0.,-p.dt*a.v.y);
            q.moveSteps+=q.teeth==it;q.fixedSteps+=q.ledges==it;
        }''')
    s=once(s,'watching=false;', 'watching=false;record(true);')
    s=once(s,'watching=true;', 'record(true);watching=true;')
    s=once(s,'trace<<setprecision(9)','trace<<setprecision(13)')
    (tmp/'feed_contacts_261230_1531.hpp').write_text(h)
    (tmp/'record.cpp').write_text(s)
    solver.BIN=tmp/'capture'
    subprocess.run(['c++','-O3','-std=c++17',str(tmp/'record.cpp'),'-o',str(solver.BIN)],check=True)

def capture(pack,tag,name,us,turns,tmp):
    files=[p for folder in ('results','check') for p in (ROOT/folder).glob(tag+'_2*.csv')]
    candidates=[]
    for f in files:
        with f.open() as fh:
            rows=[r for r in csv.DictReader(fh) if r['case']==OFF and r['design']==name and r['signature']==pack['signature'] and float(r['us'])==us and int(r['cycles'])==turns]
            if rows:candidates.append((f,rows))
    assert len(candidates)==1,(name,tag,pack['seed'],pack['pill'],files)
    f,rows=candidates[0]
    trace=tmp/'positions.csv'
    rec=solver.run((name,pack,OFF,us,turns),trace=trace)
    assert len(rec)==len(rows)
    for r,t in zip(rec,rows):
        bad=[k for k in t if k not in r or str(r[k])!=t[k]]
        assert not bad,(name,r['turn'],bad)
    print(name, f.name, len(rec),'commands matched', [r['drops'] for r in rec],flush=True)
    nc=len(pack['q']);nposes=2+6*nc+8
    arr=np.loadtxt(trace,delimiter=',')
    end=rec[0]['closure_s']
    arr=arr[arr[:,0]<=end+1e-8]
    assert abs(end-arr[-1,0])<1e-9 and arr.shape[1]==nposes+nc*4 and np.max(np.diff(arr[:,0]))<.00500001
    poses=arr[:,2:nposes-8].reshape(len(arr),nc,6)
    tracks=arr[:,nposes:].reshape(len(arr),nc,4)
    assert np.max(np.abs(poses[0,:,:3]-np.asarray(pack['q'])[:,:3]))<1e-7
    assert np.max(np.abs(np.linalg.norm(poses[:,:,3:],axis=2)-1))<1e-7
    delta=poses[:,:,1]-poses[0,:,1]
    assert np.max(abs(delta-tracks[:,:,0]+tracks[:,:,1]))<1e-6
    c=DATA['configs'][BASE][pack['pill']]
    i=rec[0]['deck_id']; assert i>=0
    x,y,z,u,v,w=poses[-1,i]
    tip=y+(c['length']-c['diameter'])*abs(v)/2+c['diameter']/2+c['lane']/2
    assert abs(tip-rec[0]['tip'])<1e-5
    tid=rec[0]['seat'] if rec[0]['seat']>=0 else i
    print('target',tid,'tip',round(tip,2),'center change',round(delta[-1,tid],2),'total tracking',tracks[-1,tid],flush=True)
    cfg=dict(arm=name,case=OFF,pack=pack['pill'],seed=pack['seed'],signature=pack['signature'],us=us,cycles=turns,
            records=rec,geometry=shape(name,pack['drum']),motion=motion(name),profile=asdict(cases[name]),
            c=c,archive=str(f.relative_to(ROOT)),tid=tid)
    return json.dumps(cfg,default=lambda a:a.tolist()),arr[:,:nposes],tracks

def main():
    p=argparse.ArgumentParser()
    p.add_argument('module');p.add_argument('adv');p.add_argument('seed',type=int);p.add_argument('pill')
    p.add_argument('tags',nargs=2);p.add_argument('--us',type=float,default=12.5);p.add_argument('--turns',type=int,default=5)
    p.add_argument('--prefix',default='poses')
    a=p.parse_args()
    importlib.import_module(a.module)
    packs=OLDER+LARGE
    for f in (ROOT/'input').glob('rail_fills*.json'):packs.extend(json.loads(f.read_text())['packs'])
    pack,=[q for q in packs if q['pill']==a.pill and q['seed']==a.seed]
    us=int(a.us) if a.us.is_integer() else a.us
    data={}
    with TemporaryDirectory(dir=HERE) as d:
        sensor(Path(d))
        for i,name in enumerate((REF,a.adv)):
            info,pos,tr=capture(pack,a.tags[i],name,us,a.turns,Path(d))
            data[f'meta{i}']=info;data[f'samples{i}']=pos;data[f'tracks{i}']=tr
    assert np.array_equal(data['samples0'][0,:-8],data['samples1'][0,:-8])
    path=HERE/f'{a.prefix}_{stamp()}.npz'
    with path.open('xb') as f:np.savez_compressed(f,**data)
    print(path)
if __name__=='__main__':main()
