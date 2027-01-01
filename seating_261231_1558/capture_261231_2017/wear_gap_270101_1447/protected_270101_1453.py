"""Replay selected outliers with an otherwise identical 6 N/mm link. One worker."""
from pathlib import Path
import sys,os
D=Path(__file__).resolve().parent
os.environ['TMPDIR']=str(D)
F=D.parent/'gentle_270101_1444'
sys.path.insert(0,str(F))
from coupling_270101_1447 import engine, spring_observe, ct, np, csv, read, key, E, C, compare_motion, Narrow, ref, damped
import coupling_270101_1447 as coupler
import hashlib
TAG='270101_1453'
def instrument():
    p=D/f'trace_{TAG}.cpp'
    src=(F/'coupled_270101_1447.cpp').read_text()
    for a,b in [
        ('#include "exposure_270101_1444.hpp"','#include "../gentle_270101_1444/exposure_270101_1444.hpp"'),
        ('double*statsRail){','double*statsRail,double*trace){'),
        ('        if(k%stride==0)copy(','''        trace[5*k]=a;
        for(int trackindex=0;trackindex<4;++trackindex)
            trace[5*k+1+trackindex]=d->qpos[m->jnt_qposadr[ids[4+trackindex]]];
        if(k%stride==0)copy(''')]:
        assert src.count(a)==1
        src=src.replace(a,b)
    if not p.exists():p.open('x').write(src)
    assert p.read_text()==src
    fun=engine(p)
    fun.argtypes=list(spring_observe.argtypes)+[ct.c_void_p]
    return fun

def main():
    tracer=instrument()
    current=[]
    def log(*args):
        arr=np.full((args[3]+1,5),np.nan)
        current.append(arr)
        return tracer(*args,arr.ctypes.data)
    coupler.spring_observe=log
    with (D/'tracking_budget_270101_1451.csv').open()as fp:
        request=[q for q in csv.DictReader(fp)if q['flagged_interfaces']]
    assert len(request)==5
    orig=read('extreme')
    output=[]
    for q in request:
        old,=[r for r in orig if all(r[k]==q[k]for k in ('face','seed','us','K_N_mm'))]
        i,load,rep=key(old)
        off=173000000 if i in E else 121000000 if i in C else 146000000
        job=(i,load,rep,float(q['us']),1)
        new,=compare_motion(job,Narrow,off,[(ref if q['face']=='base'else damped,6)])
        new={k:('' if v is None else str(v))for k,v in new.items()}
        mismatch={k:(old[k],str(new[k]))for k in old if old[k]!=str(new[k])}
        assert not mismatch,mismatch
        raw=current.pop()
        count=int(np.sum(np.isfinite(raw[:,0])))
        a=raw[:count].copy()
        assert count==int(old['end'])*round(.01e6/float(q['us']))+1,(count,old['end'])
        assert np.isfinite(a).all()
        theta=a[:,0]
        ideal=np.stack([2.7*np.sin(theta),1.25*np.cos(theta-np.deg2rad(115.))],1)
        error=a[:-1,1:].reshape(-1,2,2)-ideal[:-1,None,:]*np.array([1,-1])[None,:,None]
        assert np.allclose(np.max(abs(error),axis=(0,1)),[float(old[k])for k in ['error_y_mm','error_z_mm']],atol=1.e-7)
        assert abs(float(old['tracking_mm'])-np.linalg.norm(error,axis=2).max())<1.e-7
        out={k:old[k]for k in ('case','seed','load','rep','us','face','tracking_mm','link_peak_N','outcome','lower')}
        out.update(matched_fields=len(old),position_samples=count,pose_sha256=hashlib.sha256(a.tobytes()).hexdigest())
        for side,id in [('L',1),('R',3)]:
            y,z=a[:,id:id+2].T
            for metric,values in [('lip',3.05-y),('sill',1.60+z),('end',3.90+y),('hood',(.45+np.hypot(1.25*np.sin(np.deg2rad(115))-.16*2.7,1.25*np.cos(np.deg2rad(115)))-z+.16*y)/np.sqrt(2.0256))]:
                ix=int(np.argmin(values))
                out[side+'_'+metric+'_mm']=values[ix]
                out[side+'_'+metric+'_s']=ix*float(q['us'])*1.e-6
        print(i,out['matched_fields'],out['L_lip_mm'],out['R_lip_mm'],out['L_hood_mm'],out['R_hood_mm'],flush=True)
        output.append(out)
        if '--save'in sys.argv:
            with (D/f"rails{q['seed']}_{TAG}.npz").open('xb')as f:np.savez_compressed(f,phase_Ly_Lz_Ry_Rz=a)
    if '--save'in sys.argv:
        with (D/f'replays_{TAG}.csv').open('x')as f:
            w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
if __name__=='__main__':main()
