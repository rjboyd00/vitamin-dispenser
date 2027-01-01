"""Log pre-integration poses at 1 kHz. Rebuild the model's contact surfaces in local body coordinates."""
from deflector_270101_1136 import *
import guide_270101_0024.mechanisms_270101_0029 as m
import base_270101_0121 as b, additional_270101_0129 as a, corner_270101_0208 as cor, zone_270101_0205 as zz, crank_261231_2320.candidates_261231_2339 as crank
from cassette_270101_0155 import pockets
import approach_270101_1135 as at, traceback,sys
from concurrent.futures import ThreadPoolExecutor

from forces_270101_0148 import render
import mujoco,subprocess,json
lib=Path(mujoco.__file__).parent
dest=Path(__file__).resolve().with_suffix('.dylib')
if not dest.exists():
    src=render()
    s='b.lo.z>=-.03'
    assert src.count(s)==1
    src=src.replace('extern "C" int pilot(','''static thread_local double fallBy=0,cutBy=0;
extern "C" void profile(double a,double b){fallBy=a;cutBy=b;}
extern "C" int pilot(''')
    src=src.replace(s,'clearFloor').replace('bool seat=b.lo.x','''bool clearFloor=true;
                for(int u=0;u<m->mesh_vertnum[pieces[hit].mesh];u++){
                    const auto &v=pieces[hit].v[u];
                    double floor=-fallBy*v.y/(L+1.5)-cutBy*max(0.,1.-v.y/1.4);
                    if(v.z<floor-.03){clearFloor=false;break;}
                }
                bool seat=b.lo.x''')
    assert src.count('mj_step(m,d);')==1
    src=src.replace('extern "C" int pilot(','''static thread_local double *poses=nullptr;
extern "C" void record12(double* p){poses=p;}
extern "C" int pilot(''').replace("mj_step(m,d);", """mj_step(m,d);
        if(poses && k%every==0 && k/every<4000){
             auto w=poses+7*m->nbody*(k/every);
             for(int j=0;j<m->nbody;j++){copy_n(d->xpos+3*j,3,w+7*j);copy_n(d->xquat+4*j,4,w+7*j+3);}
        }""")
    subprocess.run(['/usr/bin/clang++','-std=c++17','-pipe','-O3','-dynamiclib','-I'+str(lib/'include'),'-x','c++','-','-x','none',str(lib/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(lib),'-o',str(dest)],input=src,text=True,check=True)
rec=ct.CDLL(str(dest))
for key in ('brakes','beginning','ending','pilot','configure','history','cam','instrument','get_events','initialize','metrics','trace','optical','opticalStats','channels','wheel','schedule','observe'):
    prior=getattr(drv11,key);f=getattr(rec,key);f.restype=prior.restype;f.argtypes=prior.argtypes
rec.profile.argtypes=[ct.c_double,ct.c_double];rec.profile.restype=None
rec.record12.argtypes=[ct.c_void_p];rec.record12.restype=None
stage.camlib=mod.drv=core.sim=core9.drv=cm.drv=base10.s9=measured.probe=joined.driver=rec
seat.driver=rec.pilot
def surface(model,j):
    g=model.geom(j)
    if int(g.type[0])==7:
        h=int(g.dataid[0]);a=model.mesh_vertadr[h];b=model.mesh_faceadr[h]
        v=model.mesh_vert[a:a+model.mesh_vertnum[h]].astype(float)
        f=model.mesh_face[b:b+model.mesh_facenum[h]].astype(int)
    elif int(g.type[0])==6:
        v=g.size*np.array([[a,b,c]for c in (-1,1)for b in (-1,1)for a in (-1,1)])
        f=np.array([[a,b,c]for i,j,k,l in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]for a,b,c in [(i,j,k),(i,k,l)]])
    elif int(g.type[0])==5:
        n=48;r,h=g.size[:2];ang=np.arange(n)*2*np.pi/n
        v=np.array([(r*np.cos(t),r*np.sin(t),z)for z in (-h,h) for t in ang])
        f=np.array([face for j in range(n) for k in [(j+1)%n] for face in [(j,k,k+n),(j,k+n,j+n)]]+
                   [face for j in range(1,n-1)for face in [(0,j+1,j),(n,j+n,j+n+1)]])
    else:
        assert int(g.type[0])==3
        r,length=g.size[:2];v=[];f=[];n=24
        for sign in [-1,1]:
            for a in np.linspace(-np.pi/2,0,7) if sign<0 else np.linspace(0,np.pi/2,7):
                for k in range(n):
                    b=2*np.pi*k/n
                    j0=len(v);next1=j0+1 if k<n-1 else j0+1-n
                    if j0>=n:f.extend([(j0-n,next1-n,next1),(j0-n,next1,j0)])
                    v.append([r*np.cos(a)*np.cos(b),r*np.cos(a)*np.sin(b),sign*length+r*np.sin(a)])
        v=np.array(v);f=np.array(f)
    v=v@native.plan.rotation(g.quat).T+g.pos
    assert f.min()>=0 and f.max()<len(v)
    return v.round(5).tolist(),f.tolist()
def capture(arm,rep,case,axis,schedule,ref,us,load):
    q=relabel(getrig(arm,axis,case,load,rep,us))
    q.errors=1;q.pair=1;q.frames=[]
    reset_layout(q,arm,True,0.)
    buf=np.full((4000,q.model.nbody,7),np.nan)
    run=q.run;history=[]
    def log(*a,**kw):
        rec.record12(buf.ctypes.data if not history else None)
        try:r,t=run(*a,**kw)
        finally:rec.record12(None)
        history.append(t)
        return r,t
    q.run=log;rec.schedule(*schedule)
    rec.profile(getattr(arm,'descent',0.),getattr(arm,'chamfer',0.))
    try:rs,ts=arm.simulate(q,load,'nominal')
    finally:rec.schedule(-1.,0.,0,0)
    r=rs[0];t=ts[0];p=buf[:len(t)]
    assert np.isfinite(p).all()
    assert np.max(np.abs(t[:,:,9:12]-p[:,12:,:3]))<.001
    pose=hashlib.sha256(q.q.tobytes()).hexdigest()[:12]
    if ref:
        source=next((OUT if ref in ['edge','rollers','passive'] else ROOT).glob(ref+'_*.csv.gz'))
        with gzip.open(source,'rt')as z:refs=[x for x in csv.DictReader(z)if x['variant']==arm.name and x['tag']==r['tag'] and float(x['us'])==us]
        for x,y in zip(rs,refs,strict=True):
            assert y['pose']==pose,(y['pose'],pose)
            for k in ('outcome','through','drive_ok','numerical','confirmed'):assert str(x[k])==y[k],(x[k],y[k])
            assert abs(float(y['trigger_s'])-x['trigger_s'])<.000001
    geoms=[]
    for j in range(q.model.ngeom):
        if not q.model.geom_contype[j] and j<q.model.ngeom-q.n:continue
        g=q.model.geom(j);v,f=surface(q.model,j)
        geoms.append(dict(name=g.name or 'part'+str(j),b=int(g.bodyid[0]),group=int(q.groups[j]),v=v,f=f))
    last=len(p)-1
    if r['trigger_s']>0:last=min(last,round(r['trigger_s']*1000)+670)
    assert set(range(12,12+q.n)).issubset(g['b'] for g in geoms)
    frames=[[k,p[k].round(6).tolist()]for k in range(0,last+1,5)]
    return dict(name=arm.name,pose=pose,screen=int(r['screen']),nsteps=len(rs),through=int(r['through']),confirmed=int(r['confirmed']),id=r['tag'],trigger=round(r['trigger_s']*1000,3) if r['trigger_s']>0 else -1,
        outcome=r['outcome'],geoms=geoms,frames=frames)

T='270101_1145'
recordings=OUT/('takes_'+T);recordings.mkdir(exist_ok=True)
jobs=[]
def group(chapter,arms,ref='',seed=602,schedule=(.002,0.,0,0),axis=AXES[0],case=9013,us=125,load='pile',key=None):
    for arm in arms:
        num=len(jobs)+1;label=key or arm.name
        meta=dict(num=num,chapter=chapter,key=label,path=f'clips_{T}/{num:03d}_{label}_{T}.mp4',
                  checked=bool(ref),seed=seed,case=case,count=5 if load=='pile' else 1,us=us)
        jobs.append((meta,(arm,seed,case,axis,schedule,ref,us,load)))
off=(-1.,0.,0,0)
for title,settings in [('Drive profiles',crank.SPECS),('Last tooth',crank.ARMS),('Landing lip',crank.LIPS),('Center gap',crank.CENTER)]:
    group(title,settings,schedule=off)
for axis in crank.AXES:group('Roller axes',[crank.CENTER[-2]],axis=axis,schedule=off,key=axis.name)
group('Transfer geometry',m.matrix,schedule=off)
group('Guide entrance',b.arms,schedule=off)
group('Carriage mass',b.loads,schedule=off)
for label,*sched in b.choices:group('Braking',[replace(b.A[0],name=label)],schedule=sched)
group('Bridge fingers',[b.Carriage('sloped',groove='finger',x=5.20,width=3.6,height=3.5),b.Carriage('flat_tip',groove='finger',x=5.05,width=5.30,height=.65),*a.panel])
group('Finger and tooth pairs',combined)
group('Roller direction',variants,'direction')
group('Pocket and floor',pockets[1:3],'relative')
group('Pocket and floor',pockets[3:],'cassette')
group('Surface friction',zz.localized,'zone')
group('Diagonal guides',cor.diagonal,'angled')
group('Long roller',rollers,'rollers')
group('Passive guides',passive,'passive')
group('Blocked approach',[rollers[0]],'rollers',seed=601)
group('Edge starts',[at._Approach(arm) for arm in [control,*rollers,*passive]],'edge',seed=682,us=62.5,load='solo')
for i in shapes:group('Shape panel',[rollers[0]],'rollers',case=i,key=a.lib.cases[i]['shape'])
def task(item):
    meta,args=item
    p=recordings/(Path(meta['path']).stem+'.json.gz')
    try:
        if p.exists():
            with gzip.open(p,'rt')as f:o=json.load(f)
        else:
            o=capture(*args)
            with gzip.open(p,'xt',compresslevel=1)as f:json.dump(o,f,separators=(',',':'),allow_nan=False)
        return dict(meta,**{k:o[k] for k in ['trigger','outcome','pose','screen','through','confirmed','nsteps']})
    except Exception:
        print('ERROR',meta['num'],meta['key'],traceback.format_exc(),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        rows=list(pool.map(task,jobs))
    print(len(jobs),sum(bool(r)for r in rows),flush=True)
    if all(rows):
        (OUT/('playlist_'+T+'.json')).write_text(json.dumps(rows,indent=1))

