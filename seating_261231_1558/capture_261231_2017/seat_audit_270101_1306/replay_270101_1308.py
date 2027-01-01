"""Run only the fixed arm of run_shared, instrumenting contact classes without changing the dynamics."""
import sys,threading,zipfile,io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
src=here.parent/'clutch_270101_1243'
sys.path.insert(0,str(src))
import shared_270101_1256 as u
import broad_270101_1249 as broad
import numpy as np
import ctypes as ct
import subprocess,csv,gzip,time

def archived():
    with gzip.open(src/'shared_270101_1256.csv.gz','rt')as f:
        r=[x for x in csv.DictReader(f)if x['fixed']=='True']
    assert len(r)==432 and len(set(x['seed']for x in r))==432
    return r

data=threading.local()
class Traced(u.Inspect):
    def inspect(self,c):
        r=super().inspect(c)
        data.trace=self.arrays
        return r

def instrument():
    v=u.source.read_text()
    v=v.replace('crossed[i]=1;','''crossed[i]=1;
                double* event=report+23+3*i;
                event[0]=t+m->opt.timestep;event[1]=p[0];event[2]=p[1];''')
    v=v.replace('extern "C" int simulate','''static thread_local double trace[345][5][6][5];
extern "C" void* readTrace(){return &trace[0][0][0][0];}
extern "C" int simulate''')
    v=v.replace('    const bool live=', '''    for(auto &f:trace) for(auto &p:f) for(auto &c:p)for(auto &e:c)e=0;
    const bool live=''')
    v=v.replace('auto&c=d->contact[j];','''auto&c=d->contact[j];
            for(int h:{0,1}){
                int p=m->geom_bodyid[c.geom[h]]-(m->nbody-n);
                if(p<0 || p>=n || c.efc_address<0 || c.dist>=0)continue;
                int g=c.geom[1-h],bdy=m->geom_bodyid[g];
                int group=bdy==0?0:bdy==1?1:bdy<=3?2:bdy==4?3:bdy<=6?4:5;
                double cf[6]; mj_contactForce(m,d,j,cf);
                for(int frame:{k/tick,344}){
                    if(frame==344 && (turn<0 || d->qpos[m->jnt_qposadr[ids[8]]]>PI/4))continue;
                    auto &c0=trace[frame][p][group];
                    if(-c.dist>c0[0]){c0[0]=-c.dist;c0[1]=g;c0[2]=t;}
                    c0[3]=max(c0[3],cf[0]/1e6);
                    c0[4]+=1;
                }
            }''')
    target=here/'trace_270101_1308.cpp'
    with target.open('x') as f:f.write(v)
    path=target.with_suffix('.dylib')
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(u.M/'include'),str(target),
                       str(u.M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(u.M),'-o',str(path)],check=True)
    lib=ct.CDLL(str(path))
    lib.simulate.argtypes=broad.wide.argtypes;lib.simulate.restype=ct.c_int
    lib.readTrace.argtypes=[];lib.readTrace.restype=ct.POINTER(ct.c_double)
    broad.wide=lib.simulate
    u.core.Trial=Traced
    return lib

def replay(row):
    i=int(row['case']);cls=u.assignment[i]
    job=i,row['load'],int(row['rep']),62.5,1
    x,=u.test(job,[u.debounce],90000000,cls)
    x.update(insert=cls.target,fixed=True)
    assert len(row)==len(x)
    for k,val in x.items():
        assert (str(val) if val is not None else "")==row[k],(k,val,row[k],row['seed'])
    q,st,ev,rep=data.trace
    trace=np.ctypeslib.as_array(driver.readTrace(),shape=(345,5,6,5))
    assert abs(trace[:344,:,:,0].max()-st[0])<1.e-8
    b=io.BytesIO()
    np.savez(b,q=q,st=st,ev=ev,rep=rep,trace=trace)
    return row['seed']+'.npz',b.getvalue()
if __name__=='__main__':
    driver=instrument()
    t=time.time()
    with zipfile.ZipFile(here/'replay_270101_1308.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as f,ThreadPoolExecutor(3)as pool:
        for k,(name,b) in enumerate(pool.map(replay,archived()),1):
            f.writestr(name,b)
            if k%24==0:print(k,round(time.time()-t,1),flush=True)

