"""Capture matched solo capsule trajectories without altering the production binary."""
from pathlib import Path
from datetime import datetime
import subprocess,csv,tempfile,sys
import numpy as np
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.path.insert(0,str(SRC))
sys.dont_write_bytecode=True
import solo_261230_1536 as solo
from clearance_261230_1535 import survey,cases,shape
NAMES=['raise28','raise_lock']
PILL='size00' if '--size00' in sys.argv else 'BA1'
ANGLE,X=(70,-1.4) if '--tilted' in sys.argv else (0,0)
PREFIX=('size00_' if PILL=='size00' else '')+('tilted_' if ANGLE else '')
PREAMBLE=r"""
        ofstream samples("SAMPLE_PATH");
        samples<<setprecision(17)<<"t,x,y,z,ux,uy,uz,y1,z1,y2,z2\n";
        const int every=lround(.002/p.dt);
        auto capture=[&](int j){
            samples<<j*p.dt<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z<<','<<a.u.x<<','<<a.u.y<<','<<a.u.z
                   <<','<<pos[1].y<<','<<pos[1].z<<','<<pos[2].y<<','<<pos[2].z<<'\n';
        };
"""
def compile_probe(tmp,path):
    source=(SRC/'solo_261230_1536.cpp').read_text()
    for old,new in [
        ('auto &a=b[0];','auto &a=b[0];'+PREAMBLE.replace('SAMPLE_PATH',str(path))),
        ('offsets(t);integrate','offsets(t);if(j%every==0)capture(j);integrate'),
        ('closure();\n        cout<<','offsets(3.5);capture(lround(3.5/p.dt));closure();\n        cout<<')]:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    app=tmp/'solo_capture';file=tmp/'capture.cpp';file.write_text(source)
    subprocess.run(['c++','-O3','-std=c++17','-I',str(SRC),str(file),'-o',str(app)],check=True)
    return app
def save(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def capture(tmp,name,probe,path):
    task=(name,PILL,ANGLE,X,25)
    reference=solo.single(task)
    old=solo.EXE
    try:
        solo.EXE=probe
        observed=solo.single(task)
    finally:
        solo.EXE=old
    assert reference==observed,(reference,observed)
    if name=='raise28':
        with (HERE.parent/'results/lift_261230_1537.csv').open() as f:
            sample,=[r for r in csv.DictReader(f) if r['design']=='u5t4stagger17' and r['pill']==PILL and r['angle']==str(ANGLE) and r['x']==str(X)]
        assert all(str(observed[k])==v for k,v in sample.items() if k!='design')
    a=np.loadtxt(path,delimiter=',',skiprows=1)
    assert a.shape==(1751,11)
    assert np.max(abs(a[:,0]-np.arange(1751)*.002))<1e-12
    assert np.max(abs(np.linalg.norm(a[:,4:7],axis=1)-1))<1e-12
    assert abs(a[250,2]-float(observed['y0']))<1e-7 and abs(a[250,3]-float(observed['z0']))<1e-7
    assert abs(a[-1,2]-float(observed['end_y']))<1e-7 and abs(a[-1,3]-float(observed['end_z']))<1e-7
    cfg=cases[name]
    t=a[:,0]; amp=.5-.5*np.cos(np.pi*np.clip((t-.5)/.1,0,1)); phase=2*np.pi*cfg.hz*t
    y=cfg.ry*amp*np.sin(phase);z=cfg.rz*amp*np.cos(phase)
    assert np.max(abs(a[:,7:]-np.column_stack((y,z,-y,-z))))<1e-8
    return observed,a,path.read_bytes()
def main():
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        tmp=Path(d);path=tmp/'trajectory.csv'
        app=compile_probe(tmp,path)
        if not solo.EXE.exists():
            solo.EXE=tmp/'solo'
            subprocess.run(['c++','-O3','-std=c++17',str(SRC/'solo_261230_1536.cpp'),'-o',str(solo.EXE)],check=True)
        runs=[capture(tmp,n,app,path) for n in NAMES]
    assert np.array_equal(runs[0][1][:251],runs[1][1][:251])
    for dr in ('H22','H24'):
        a,b=[shape(n,dr) for n in NAMES]
        assert len(a)==len(b) and all(np.array_equal(x['vertices'],y['vertices']) for x,y in zip(a,b))
    checks,warnings=survey(NAMES)
    assert checks and not warnings,warnings
    for name,(r,a,data) in zip(NAMES,runs):
        p=HERE/f'{PREFIX}{name}_{stamp}.csv'
        with p.open('xb') as out:out.write(data)
        print(p,r['seated'],r['max_advance'],r['lip_time'])
    save(HERE/f'{PREFIX}raise_summary_{stamp}.csv',[r[0] for r in runs])
    save(HERE/f'{PREFIX}raise_bounds_{stamp}.csv',checks)
    print(len(checks),sum(r['separated'] for r in checks),min(r['min_positive_axis_gap_mm'] for r in checks))
if __name__=='__main__':main()
