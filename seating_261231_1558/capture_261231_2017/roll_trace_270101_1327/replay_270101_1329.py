"""Track the exiting body at each integration step. Verify all fields of the matching archive."""
import sys,gzip,csv,ctypes as ct,zipfile,io,time
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
D=Path(__file__).resolve().parent
L=D.parent/'landing_270101_1307'
sys.path.insert(0,str(L))
import permit_270101_1319 as p
rows=list(csv.DictReader(open(L/'edge_rolls_270101_1323.csv')))
panel={62.5:(p.new_panel(),121000000),31.25:(p.untouched(),146000000)}
source={}
for name in ('local','fresh'):
    with gzip.open(L/(name+'_270101_1319.csv.gz'),'rt')as f:
        source.update({r['seed']:r for r in csv.DictReader(f)if r['arm']=='local'})

def compile_observer():
    v=(L/'permit_270101_1319.cpp').read_text()
    v=v.replace('extern "C" int simulate','''static thread_local int focused;
static thread_local double* buf;
extern "C" void sample(int id,double* addr){ focused=id;buf=addr;}
extern "C" int simulate''')
    v=v.replace('if(k%stride==0)copy', '''double *sample=buf+k*10;
        copy(d->qpos+nq-7*(n-focused),d->qpos+nq-7*(n-focused)+7,sample);
        sample[7]=d->qpos[m->jnt_qposadr[ids[8]]];
        sample[8]=d->qpos[m->jnt_qposadr[ids[10]]];
        if(k%stride==0)copy''')
    v=v.replace('auto&c=d->contact[j];','''auto&c=d->contact[j];
            if(c.dist<0 && c.efc_address>=0)for(int z:{0,1})if(m->geom_bodyid[c.geom[z]]==m->nbody-n+focused){
                int g=c.geom[1-z],b=m->geom_bodyid[g];
                int cat=b==0?((g>=21&&g<=23)?7:(g>=108&&g<=110)?8:0):b<=6?b:9;
                sample[9]=int(sample[9])|(1<<cat);
            }''')
    path=D/'tracker_270101_1329.cpp'
    with path.open('x')as f:f.write(v)
    fun=p.engine(path)
    lib=ct.CDLL(str(path.with_suffix('.dylib')))
    lib.sample.argtypes=[ct.c_int,ct.c_void_p];lib.sample.restype=None
    return fun,lib

def session(r):
    us=float(r['us']);job=(int(r['case']),r['load'],int(r['rep']),us,1)
    return p.make_trial(job,p.guarded,*panel[us],p.Local)

def worker(r):
    tr=session(r)
    s=tr.s
    ref=source[r['seed']]
    leader=int(ref['lower_ids'])
    z=np.zeros((int(4.7/s.dt)+1,10))
    lib.sample(leader,z.ctypes.data)
    tr.solver=fun
    y=tr.trial()
    assert set(y)==set(ref)
    for k,val in y.items():assert str(val if val is not None else '')==ref[k],(r['seed'],k,val,ref[k])
    t=int(y['turn'])
    q,st,ev,status=tr.arrays
    stride=round(.01/s.dt)
    z=z[:t*stride+1]
    assert np.array_equal(z[::stride,:7],q[:t+1,-7*s.n:].reshape(-1,s.n,7)[:,leader])
    a,b,c,d=z[:,3:7].T
    tilt=abs(2*(a*b+c*d))<np.cos(np.deg2rad(75))
    pitch=abs(1-2*(b*b+c*c))<np.sin(np.deg2rad(20))
    edge=tilt&pitch
    final=0 if not edge[-1]else 1+max(np.flatnonzero(~edge),default=-1)
    loc='other'if not final else 'rear'if z[final,1]<-21.675 else 'ramp'if z[final,1]<-12.675 else 'mouth'if z[final,2]>22 else 'pocket'
    k=round(.001/s.dt)
    # Store fine samples only for orientation and contact transitions. Full frame snapshots stay at 10 ms.
    cut=np.flatnonzero((np.diff(edge.astype(int))!=0)|(np.diff(tilt.astype(int))!=0))+1
    keep=np.union1d(np.arange(0,len(z),k),cut)
    out=io.BytesIO()
    np.savez(out,q=q,st=st,ev=ev,status=status,motion=z[keep],ticks=keep)
    return r['seed'],loc,out.getvalue()

if __name__=='__main__':
    fun,lib=compile_observer()
    assert len(rows)==169
    t=time.time()
    summary=Counter()
    with zipfile.ZipFile(D/'rolls_270101_1329.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as f,ThreadPoolExecutor(3)as pool:
        for k,(seed,loc,v) in enumerate(pool.map(worker,rows),1):
            f.writestr(seed+'.npz',v);summary[loc]+=1
            if k%20==0 or k==169:print(k,summary,round(time.time()-t,1),flush=True)

