"""Sample the simulated first loading dwell, including exact dwell endpoints, and check all original solver metrics."""
from pathlib import Path
import sys,tempfile,argparse,importlib
here=Path(__file__).resolve().parent
src=here.parent/'source'
sys.path.insert(0,str(src))
import feed_261230_1530 as rig
from screen_261231_0019 import TEST,OFF,REG,DATA,BASE,motion,shape,ROOT,np,json,csv,subprocess,stamp,asdict
def archive(files):
    for file in files:
        with file.open() as f:
            yield from csv.DictReader(f)
def build(out):
    # Add two trace samples, with no changes in integration or force evaluation.
    s=(src/'drive_261230_1531.cpp').read_text()
    def patch(a,b):
        nonlocal s
        assert s.count(a)==1
        s=s.replace(a,b)
    patch('void record(){','void record(bool force=false){')
    patch('|| it%int(round(.005/p.dt))','|| (!force && it%int(round(.005/p.dt)))')
    patch('watching=true;', 'record(true);watching=true;')
    patch('watching=false;', 'record(true);watching=false;')
    patch('rig.trace<<setprecision(9)','rig.trace<<setprecision(14)')
    (out/'sample.cpp').write_text(s)
    rig.BIN=out/'sample'
    subprocess.run(['c++','-std=c++17','-O3','-I',str(src),str(out/'sample.cpp'),'-o',str(rig.BIN)],check=True)
def capture(name,p,us,n,rows,path):
    chosen=[q for q in rows if q['design']==name and q['signature']==p['signature'] and q['case']==OFF and float(q['us'])==us and int(q['cycles'])==n]
    assert len(chosen)==n,(name,len(chosen),n)
    rec=rig.run((name,p,OFF,us,n),path)
    assert len(rec)==n
    for q,r in zip(chosen,rec):
        bad=[k for k in r if str(r[k])!=q[k]]
        assert not bad,(name,bad)
    samples=np.loadtxt(path,delimiter=',')
    t=rec[0]['closure_s']
    cfg=DATA['configs'][BASE][p['pill']]
    dwell=cfg['dwell']
    samples=samples[(samples[:,0]>=t-dwell-1e-7)&(samples[:,0]<=t+1e-7)]
    assert abs(samples[0,0]-(t-dwell))<1e-7 and abs(samples[-1,0]-t)<1e-7
    a=samples[:,2:-8].reshape(len(samples),len(p['q']),6)
    assert abs(np.linalg.norm(a[:,:,3:],axis=2)-1).max()<1e-7
    x,y,z,u,v,w=a[-1,rec[0]['lead']]
    nose=y+(cfg['length']-cfg['diameter'])*abs(v)/2+cfg['diameter']/2
    assert abs(nose-rec[0]['nose'])<1e-6
    print(name,'closure',t,'lead',rec[0]['lead'],'seat',rec[0]['seat'],'drops',[r['drops'] for r in rec],'max theta',abs(samples[:,1]).max(),flush=True)
    return dict(name=name,pack=p['pill'],seed=p['seed'],law=OFF,us=us,signature=p['signature'],motion=motion(name),
        config=cfg,geometry=shape(name,p['drum']),entry=asdict(REG.get(name,REG['old_stock'])),records=rec),samples
def pair(data,folder,destination):
    p,=[p for p in data['packs'] if p['pill']==data['pill'] and p['seed']==data['seed']]
    rows=list(archive(data['files']))
    out={}
    build(folder)
    for i,name in enumerate(data['designs']):
        opts,samples=capture(name,p,data['us'],data['turns'],rows,folder/'track.csv')
        out[f'meta{i}']=json.dumps(opts,default=lambda a:a.tolist())
        out[f'samples{i}']=samples
    with destination.open('xb') as f:np.savez_compressed(f,**out)
    print(destination)
def options(name='quick_stock',base='old_stock',module='screen_261231_0019',seed=155202,pill='BJ1',us=25,turns=3,tags=('entry',),validation=False):
    importlib.import_module(module)
    packs=TEST if not validation else json.loads(next((ROOT/'input').glob('validation_2*.json')).read_text())['packs']
    files=[next((ROOT/('data' if tag=='quiet' else 'results')).glob(tag+'_2*.csv')) for tag in tags]
    return dict(packs=packs,pill=pill,seed=seed,designs=(base,name),us=us,turns=turns,files=files)
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        pair(options('twelve_neat','vslow15','qualify_261231_0021',155204,'BB1',12.5,5,('quiet','qualify')),Path(tmp),here/f'capture_{stamp()}.npz')
