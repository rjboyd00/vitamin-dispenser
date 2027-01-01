"""Reintegrate selected two-tablet tests and record rigid transforms before rendering."""
from score_261231_2003 import *
from passive_261231_1942 import trigger, tapers, widen
from split_261231_1958 import SplitFloor
import subprocess
import itertools
OUT=Path(__file__).resolve().parent
M=Path(mj.__file__).parent
names=dict(RUNS,late='discharge_261231_1936',fresh='confirm_261231_2001')
def logger(group):
    src=(HERE/(names[group]+'.cpp')).read_text()
    # Log evaluated geom transforms, simultaneous with pill poses, before a second mj_step.
    a=src.index('double*r=tr+25')
    b=src.index('}',src.index('r[24]',a))
    src=src[:a]+'''double *p=tr+156*(k/every);
    for (int i=0;i<m->ngeom;i++,p+=12){
        copy_n(d->geom_xpos+3*i,3,p);copy_n(d->geom_xmat+9*i,9,p+3);
    }
    '''+src[b:]
    dll=OUT/(group+'_270101_1142.dylib')
    if not dll.exists():
        subprocess.run(['c++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),'-x','c++','-','-x','none',str(next(M.glob('libmujoco.[0-9]*dylib'))),'-Wl,-rpath,'+str(M),'-o',str(dll)],input=src.encode(),check=True)
    f=ct.CDLL(str(dll)).discharge
    f.argtypes=native.argtypes
    f.restype=ct.c_int
    return f
def solve(idx,tag,arm,f,i,r):
    k,=np.flatnonzero((JOB[:,0]==i)&(JOB[:,1]==r))
    if tag=='fresh':
        folder='confirm_261231_2001' if r<3 else 'extension_261231_2010'
        if r>=3:k-=38319
    else:folder=RUNS[tag]
    archive=HERE/folder/f'block_{k//384:04d}.npz'
    with np.load(archive) as source:
        a=source['a'][k%384]
        target,=a[a[:,4]==arm]
    seed=int(target[3])
    assert tuple(target[[0,2]])==(i,r)
    x=(SplitFloor if tag=='split' else Fixture)(i,seed,r%3)
    if tag=='taper':widen(x)
    phase,dz=np.random.default_rng(seed+300000000).random(2)
    args=np.array([x.L,x.W,x.H,x.nom_h,phase,.30*(dz-.5),0 if tag in ('taper','split') else .60,trigger(seed),tapers[x.row]])
    data=np.zeros((6,len(FIELDS)))
    pose=x.pose()
    trace=np.full((601,13,12),np.nan)
    rc=f(x.model._address,x.data._address,x.v.ctypes.data,len(x.v),pose.ctypes.data,args.ctypes.data,data.ctypes.data,arm,trace.ctypes.data,601)
    assert not rc and np.array_equal(data[arm],target[5:]),(tag,arm,i,r,rc, data[arm]-target[5:])
    m=x.model
    tr=trace[:,:m.ngeom]
    valid=np.isfinite(tr[:,0,0])
    assert valid[0] and valid.sum()==np.where(valid)[0][-1]+1 and np.isfinite(tr[valid]).all()
    out=OUT/(f'poses{idx:02d}_{i}' + ('b' if i==9013 else '') + '_270101_1142.npz')
    labels=[m.geom(j).name for j in range(m.ngeom-2)]+['lead','follower']
    np.savez_compressed(out,frames=tr[valid],size=m.geom_size,pill=m.mesh_vert,labels=labels,
        dims=[x.L,x.W,x.H],case=i,shape=SHAPES[i],rep=r,seed=seed,tag=tag,arm=arm,index=idx,
        fields=FIELDS,values=data[arm],archive=str(archive.relative_to(HERE)),row=k%384)
    print(idx,i,r,tag,arm,len(tr[valid]),data[arm,46],data[arm,37],flush=True)
if __name__=='__main__':
    idx=0
    for tag,arms in [('late',range(6)),('early',range(6)),('taper',[0,3]),('stop',[2]),('split',[0,2]),('fresh',range(4))]:
        f=logger(tag)
        for arm in arms:
            idx+=1
            for i,r in ([(9013,16)] if tag=='fresh' else [(6659,5)])+[(188,0),(12718,0)]:
                solve(idx,tag,arm,f,i,r)
