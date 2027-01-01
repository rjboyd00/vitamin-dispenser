"""Matched test fixture. mm, g, s. All trials use the previous G140-L04 drum."""
from model_261230_1440 import DATA,ROOT,Setting,Rotation,ThreadPoolExecutor,np,json,csv,io,subprocess,solid,text,time,lru_cache,stamp
from dataclasses import dataclass,replace,asdict
BASE='G140-L04'
ARCHIVE=json.loads((ROOT/'input/extended_261230_1443.json').read_text())['packs']
SCREEN=ARCHIVE[:24]
TEST=json.loads((ROOT/'input/holdout_261230_1530.json').read_text())['packs']
LAWS={'low23':(.40,.23,8000,.008),'all_smooth':(.40,.25,4000,.008)}
BIN=ROOT/'build/feeder_261231_1227'
def build():
    BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/reservoir_261231_1227.cpp'),'-o',str(BIN)],check=True)
def base(dr):
    g=DATA['geometries'][BASE][dr]
    return [dict(o,move=0,rotor=i) for i,k in enumerate(('static','rotor')) for o in g[k]]
@lru_cache(None)
def shape(name,drum):
    if name=='reference':return base(drum)
    from channel_261230_1533 import channel
    from transition_261231_0018 import transfer
    from rails_261231_0101 import reshape
    return reshape(name,drum,transfer(name,drum,channel(name,drum,base(drum))))
def motion(name):
    if name=='reference':return [0]*7
    from channel_261230_1533 import cases
    c=cases[name]
    return [c.hz,c.ry,c.rz,c.phase,c.lift,c.push,c.delay]
@lru_cache(None)
def walls(name,drum):
    w=shape(name,drum)
    return text([len(w)])+''.join(solid(o['vertices'],o['rotor'],o['id']) for o in w),text([o['move'] for o in w])
def run(task,trace=None):
    name,pack,law,us,n=task
    assert law.endswith('_quiet'), 'Whole-bottle shaker disabled in this experiment'
    c=DATA['configs'][BASE][pack['pill']]
    q=np.array(pack['q'])
    axes=Rotation.from_quat(q[:,[4,5,6,3]]).as_matrix()[:,:,2]
    e,m,k,r=LAWS[law.removesuffix('_quiet')]
    s=Setting(zones='12345678',pad_e=e,pad_mu=m,pad_k=k,pad_rr=r,us=us,cycles=n,shake=0 if law.endswith('_quiet') else 1.9)
    stream=s.header(c,len(q),turns=n)
    stream+=''.join(text([*a[:3],*u,0,0,0,0,0,0]) for a,u in zip(q,axes))
    env,groups=walls(name,pack['drum'])
    stream+=env+s.laws()+text([c['span'],c['seat'],s.ramp])+text(motion(name))+groups
    proc=subprocess.run([str(BIN)]+([str(trace)] if trace else []),input=stream,text=True,capture_output=True)
    if proc.returncode:raise RuntimeError((name,pack['pill'],pack['seed'],proc.stderr))
    out=[]
    for row in csv.DictReader(io.StringIO(proc.stdout)):
        t={k:(v if k in ('status','crossings') else int(v) if v.lstrip('-').isdigit() else float(v)) for k,v in row.items()}
        good=t['status']=='complete' and t['drops']==1 and t['pinch_ms']<10
        clean=good and t['feed_ms']<10 and t['startup_ms']<10 and not t['pending']
        out.append(dict(design=name,case=law,pill=pack['pill'],drum=pack['drum'],seed=pack['seed'],stock=len(q),signature=pack['signature'],us=us,cycles=n,**t,
          clean=int(clean),ordered=int(clean and t['seat']==t['first_lip']==t['exited'])))
    assert out and (len(out)==n or out[-1]['status']!='complete')
    return out
def jobs(names,packs,law='low23',us=25,n=3):
    return [(name,p,law,us,n) for p in packs for name in names]
def batch(tag,tasks,workers=12):
    dest=ROOT/'results'/f'{tag}_{stamp()}.csv'
    dest.parent.mkdir(exist_ok=True)
    print(dest,len(tasks),flush=True)
    for k,p,*_ in tasks:walls(k,p['drum'])
    t=time.monotonic()
    with dest.open('x',newline='') as f,ThreadPoolExecutor(workers) as pool:
        for i,rows in enumerate(pool.map(run,tasks),1):
            if i==1:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
            w.writerows(rows);f.flush()
            if i%24==0 or i==len(tasks):print(i,round(time.monotonic()-t,1),flush=True)
    return dest
def check(path):
    def obtain(p):
        with p.open() as f:return {(r['signature'],r['case'],r['turn']):r for r in csv.DictReader(f) if r['case'] in LAWS}
    a,b=obtain(ROOT/'input/extended_261230_1447.csv'),obtain(path)
    assert a.keys()==b.keys()
    for k,r in a.items():
        for col in r.keys() & b[k].keys()-{'design'}:
            assert r[col]==b[k][col],(k,col,r[col],b[k][col])
    print(len(a),'archived turns match')
if __name__=='__main__':
    build()
    check(batch('diagnosis',[('reference',p,law,12.5,5) for law in LAWS for p in ARCHIVE]))
