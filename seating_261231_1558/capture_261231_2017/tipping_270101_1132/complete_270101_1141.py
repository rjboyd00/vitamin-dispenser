"""Log pre-integration poses at 1 kHz. Rebuild the model's contact surfaces in local body coordinates."""
from rollers_270101_1135 import *
from forces_270101_0148 import render
import mujoco,subprocess,json
lib=Path(mujoco.__file__).parent
dest=Path(__file__).resolve().with_suffix('.dylib')
if not dest.exists():
    src=render()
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
def capture(arm,rep):
    q=relabel(getrig(arm,AXES[0],9013,'pile',rep,125))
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
    q.run=log;rec.schedule(.002,0.,0,0)
    try:rs,ts=arm.simulate(q,'pile','nominal')
    finally:rec.schedule(-1.,0.,0,0)
    r=rs[0];t=ts[0];p=buf[:len(t)]
    assert np.isfinite(p).all()
    assert np.max(np.abs(t[:,:,9:12]-p[:,12:,:3]))<.001
    source=OUT/'rollers_270101_1135.csv.gz' if arm!=control else ROOT/'direction_270101_0154.csv.gz'
    with gzip.open(source,'rt')as z:refs=[x for x in csv.DictReader(z)if x['variant']==arm.name and x['tag']==r['tag']]
    for x,y in zip(rs,refs,strict=True):
        for k in ('outcome','through','drive_ok','numerical','confirmed'):assert str(x[k])==y[k]
        assert abs(float(y['trigger_s'])-x['trigger_s'])<.000001
    geoms=[]
    for j in range(q.model.ngeom):
        if not q.model.geom_contype[j] and j<q.model.ngeom-q.n:continue
        g=q.model.geom(j);v,f=surface(q.model,j)
        geoms.append(dict(name=g.name or 'part'+str(j),b=int(g.bodyid[0]),group=int(q.groups[j]),v=v,f=f))
    last=len(p)-1
    if r['trigger_s']>0:last=min(last,round(r['trigger_s']*1000)+670)
    assert set(g['b'] for g in geoms)==set(range(q.model.nbody)) - ({11} if not q.model.geom('roller').contype[0] else set())
    frames=[[k,p[k].round(6).tolist()]for k in range(0,last+1,5)]
    return dict(name='Extended roller' if arm!=control else 'Original roller',id=r['tag'],trigger=round(r['trigger_s']*1000,3) if r['trigger_s']>0 else -1,
        outcome=r['outcome'],geoms=geoms,frames=frames)
if __name__=='__main__':
    runs=[capture(a,s)for a,s in [(rollers[0],602),(control,602),(rollers[0],601)]]
    print([(r['name'],r['outcome'],len(r['frames'])) for r in runs])
    with (OUT/'complete_270101_1141.json').open('x') as f:json.dump(dict(runs=runs),f,separators=(',',':'),allow_nan=False)

