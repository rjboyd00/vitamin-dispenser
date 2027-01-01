"""Record all 18 reset conditions across two commands using their archived controller."""
from hold_261231_2252 import *
import hold_261231_2252 as hold, grip_261231_2255 as grip
import gzip,csv,json,subprocess,hashlib
OUT=Path(__file__).resolve().parent/'reset_270101_1148'; OUT.mkdir(exist_ok=True)
lib=Path(mujoco.__file__).parent
dest=Path(__file__).resolve().with_suffix('.dylib')
if not dest.exists():
    src=(here/'hold_261231_2252.cpp').read_text()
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
for name in ('brakes','beginning','ending','pilot','configure','history','cam','instrument','get_events','brake_pad','read_pad'):
    prior=getattr(driver,name);f=getattr(rec,name);f.restype=prior.restype;f.argtypes=prior.argtypes
rec.record12.argtypes=[ct.c_void_p];rec.record12.restype=None
stage.camlib=mod.drv=core.sim=hold.driver=rec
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

def shot(q,setting,group):
    recs=[]
    raw=q.run
    def record(*args,**kwargs):
        buf=np.full((4000,q.model.nbody,7),np.nan)
        rec.record12(buf.ctypes.data)
        try:r,t=raw(*args,**kwargs)
        finally:rec.record12(None)
        p=buf[:len(t)]
        assert np.isfinite(p).all()and np.max(np.abs(t[:,:,9:12]-p[:,12:,:3]))<.001
        recs.append(p)
        return r,t
    q.run=record
    rr,ts=run_arm(q,setting,'pile','nominal',0.)
    with gzip.open(next(here.glob(group+'_*.csv.gz')),'rt') as f:
        refs=[r for r in csv.DictReader(f) if int(r['rep'])==120 and r['wing']=='stock' and float(r['us'])==125 and r['variant']==setting.name]
    assert len(rr)>=2
    for r,ref in zip(rr,refs,strict=True):
        for k in ['outcome','cmd','through','flags']:assert str(r[k])==ref[k],(k,r[k],ref[k])
        assert abs(r['trigger_s']-float(ref['trigger_s']))<=.000001
    geoms=[]
    for j in range(q.model.ngeom):
        if not q.model.geom_contype[j] and j<q.model.ngeom-q.n:continue
        g=q.model.geom(j);v,f=surface(q.model,j)
        geoms.append(dict(name=g.name or 'part'+str(j),b=int(g.bodyid[0]),group=int(q.groups[j]),v=v,f=f))
    p=np.concatenate(recs[:2])
    start=round(rr[0]['trigger_s']*1000)-350
    assert start>0
    frames=[[k-start,p[k].round(6).tolist()]for k in range(start,len(p),5)]
    pos=hashlib.sha256(q.q.tobytes()).hexdigest()[:12]
    meta=dict(key=setting.name,chapter=group,pose=pos,second=len(recs[0])-start,duration=len(p)-start,
              outcomes=[r['outcome']for r in rr],checked=True,path=f'{group}_{setting.name}_270101_1148.mp4')
    print(meta['path'],meta['outcomes'],pos,flush=True)
    with gzip.open(OUT/Path(meta['path']).with_suffix('.json.gz'),'xt',compresslevel=2)as f:
        json.dump(dict(meta,frames=frames,geoms=geoms),f,separators=(',',':'))
    return meta
if __name__=='__main__':
    rows=[];params=9013,'pile',120,125,'stock'
    rec.brake_pad(0.,0.,0.,0.)
    for conf in TIMINGS:
        rows.append(shot(wing.create(*params),conf,'triangles'))
    for part in grip.PARTS:
        rows.append(shot(part.make(*params),Timing(part.name),'pull_tri'))
    for name,op,force,duration in CAMS:
        q=wing.create(*params)
        rec.brake_pad(force,setup(q),.725,duration)
        rows.append(shot(q,Timing(name,op),'clamp_tri'))
    assert len({r['pose'] for r in rows})==1
    (OUT/'manifest_270101_1148.json').write_text(json.dumps(rows,indent=1))

