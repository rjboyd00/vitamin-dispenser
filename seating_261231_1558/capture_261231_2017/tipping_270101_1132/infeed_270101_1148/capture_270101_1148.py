"""Repeat 16 earlier infeed conditions and match archived results."""
import csv,gzip,json,sys,ctypes as ct,sqlite3,zlib,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'start_261231_2229'))
import wing_catalog_261231_2239 as env, path_261231_2235 as led, gaps_261231_2107 as g
import registry_261231_2109 as reg,watched_261231_2104 as watch
import numpy as np,mujoco as mj
src=(reg.HERE/'watch_261231_2104.cpp').read_text()
assert src.count('mj_step(m,d);')==1
src=src.replace('extern "C" int pilot(','''static double* sequence=nullptr;
extern "C" void record(double *a){sequence=a;}
extern "C" int pilot(''').replace('mj_step(m,d);','''if(sequence && k%every==0 && k/every<max_frames) copy_n(d->qpos,m->nq,sequence+m->nq*(k/every));
        mj_step(m,d);''')
m=Path(mj.__file__).parent
dll=D/'capture_270101_1148.dylib'
subprocess.run(['c++','-O3','-std=c++17','-dynamiclib','-I'+str(m/'include'),'-x','c++','-','-x','none',str(m/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(m),'-o',str(dll)],input=src,text=True,check=True)
drv=ct.CDLL(str(dll))
drv.record.argtypes=[ct.c_void_p];drv.record.restype=None
drv.pilot.argtypes=watch.driver.argtypes;drv.pilot.restype=watch.driver.restype;watch.driver=drv.pilot
def mesh(q,i):
    obj=q.model.geom(i)
    if obj.type[0]!=5:return led.mesh(q,i)
    rad,h=obj.size[:2];v=np.array([[rad*np.cos(a),rad*np.sin(a),z] for a in np.arange(32)*np.pi/16 for z in [-h,h]])
    return v@q.data.geom_xmat[i].reshape(3,3).T+q.data.geom_xpos[i]
initial={}
def save(q,name,k,frames,t,r,params,ref,chapter):
    assert np.allclose(t[:,:,9:12],frames[:,16:].reshape(len(t),q.n,7)[:,:,:3],rtol=0,atol=1e-7)
    a=frames[0,16:]
    initial.setdefault(chapter,a.copy());assert np.array_equal(a,initial[chapter])
    keys='code through max_mm trigger_s'.split()+(['force_ok'] if chapter=='ledges' else ['qualified'])
    if chapter=='actuation': keys[1]='released'
    assert all(np.isclose(float(r[key]),float(ref[key]),atol=1.e-6)for key in keys),[(key,r[key],ref[key])for key in keys]
    out=dict(chapter=chapter,variant=name,index=k,parameters=params,source_tag=r['tag'],seed=r['seed'],case=r['case'],shape=r['shape'],load=r['load'],step_us=125,solver=mj.__version__,duration_s=float(t[-1,0,0]),outcome=r['outcome'],matched=keys,**{key:float(r[key])for key in keys})
    out['through']=int(r['through'])
    out['file']=f'{chapter}_{k:02d}_270101_1148.mp4'
    ids=[41,42,43,44,17,65,*range(45,53),*range(54,63),*(q.model.geom(s).id for s in ['shoe','blade','floor','stop','roller']),*range(q.model.ngeom-q.n,q.model.ngeom)]
    if chapter=='actuation':
        for i,en in zip(q.observer,[params[2],params[3],params[0]]):
            if not en:ids.remove(i)
    points=[]
    for j in sorted(set(range(0,len(t),10))|{len(t)-1}):
        q.data.qpos[:]=frames[j];mj.mj_fwdPosition(q.model,q.data)
        pts={('pill'+str(i-q.model.ngeom+q.n) if i>=q.model.ngeom-q.n else q.model.geom(i).name if i>65 else str(i)):mesh(q,i).round(4).tolist()for i in ids}
        points.append([j,pts])
    print(name,out['outcome'],out['duration_s'],flush=True)
    with gzip.open(D/out['file'].replace('.mp4','.json.gz'),'wt',compresslevel=1) as f:json.dump([out,points],f,separators=(',',':'),default=lambda x:x.item())
with gzip.open(next(env.D.glob('shelves*gz')),'rt')as f:refs={r['variant']:r for r in csv.DictReader(f)if r['case']=='12564'and r['protocol']=='rest' and r['rep']=='96'}
for i,(name,params) in enumerate(led.wing.ARMS.items(),1):
    if '--acts' in sys.argv:continue
    q=led.create(12564,'pile',96,125,name);q.history=[]
    rr,tt=q.try_one(led.Condition('rest',True,.8,.45),1,66.8,keep=True)
    save(q,name,i,q.history[0],tt[0],rr[0],params,refs[name],'ledges')
db=sqlite3.connect(reg.DB.as_uri()+'?mode=ro',uri=True)
cfg=json.loads(db.execute('select settings from config').fetchone()[0]);ix=cfg['order'].index(10344)
assert cfg['loads'][0]=='last2' and cfg['rounds'][0]==10 and cfg['variants']==list(map(list,reg.VARIANTS))
data=zlib.decompress(db.execute('select payload from chunks where start=?',(ix//6*6,)).fetchone()[0])
start=g.launch_info(10344,'last2',10)
for i,(roller,pad,spine,fence,gap)in enumerate(reg.VARIANTS):
    q=g.Gap(start,gap,125,1.5,'both' if pad else 'spin')
    frames=np.empty((2863,q.model.nq));drv.record(frames.ctypes.data)
    r,t=q.measure(spine,fence,roller);drv.record(None)
    ref=dict(zip(reg.FIELDS,reg.REC.unpack_from(data,(ix%6*10+i)*reg.REC.size)))
    name=('Floating' if pad else 'Fixed')+' shoe'+(' + roller'if roller else '')+(' + spine'if spine else '')+(' + end wall'if fence else '')
    save(q,name,i+1,frames[:len(t)],t,r,reg.VARIANTS[i],ref,'actuation')
