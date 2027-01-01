"""Model input conversion, independent contact executable, and matched-start runs."""
from dataclasses import dataclass,asdict
from pathlib import Path
from datetime import datetime
from functools import lru_cache
import csv, subprocess, io, json, math, time
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import brentq
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'input/benchmark_261230_1110.json').read_text())
PACKS=DATA['packs']
BIN=ROOT/'build/softcontact_261230_1112'
def build():
    BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/dispenser_261230_1112.cpp'),'-o',str(BIN)],check=True)
def stamp():
    return datetime.now().strftime('%y%m%d_%H%M')
def text(a):
    return ' '.join(map(str,a))+'\n'
def solid(vertices,rotor=0,index=0):
    v=np.asarray(vertices,dtype=float)
    hull=ConvexHull(v)
    # Keep physical edges of the convex component, removing coplanar triangle diagonals.
    edges={}
    for tri,eq in zip(hull.simplices,hull.equations):
        for a,b in zip(tri,np.roll(tri,1)):
            edges.setdefault(tuple(sorted((a,b))),[]).append(eq[:3])
    real=[[*v[a],*(v[b]-v[a])] for (a,b),ns in edges.items() if np.linalg.norm(ns[0]-ns[1])>1e-6]
    idx=np.unique(hull.equations.round(7),axis=0,return_index=True)[1]
    planes=hull.equations[np.sort(idx)]
    return text([rotor,index,*v.min(0),*v.max(0),len(planes),len(real)])+''.join(map(text,planes))+''.join(map(text,real))
@lru_cache(None)
def geometry(design,drum):
    g=DATA['geometries'][design][drum]
    solids=[solid(s['vertices'],rot,s['id']) for rot,key in enumerate(['static','rotor']) for s in g[key]]
    return text([len(solids)])+''.join(solids)
def damping(e):
    # For linear normal damping with contact force clamped at zero on unloading.
    return brentq(lambda z: math.exp(-2*z*math.acos(z)/math.sqrt(1-z*z))-e,0.,.99999)
@dataclass(frozen=True)
class Setting:
    us:float=25
    k:float=8000
    wall:float=.30
    pair:float=.30
    roll:float=.008
    rebound:float=.65
    ramp:float=.015
    shake:float=1.9
    phase:float=0.
    def header(self,c,n,mode=0,turns=2):
        radius=c['diameter']/2
        return text([n,round(self.us*10),mode,turns,c['mass'],radius,c['length']/2-radius,self.k,damping(self.rebound),
          self.wall,self.pair,self.roll,self.shake,-c['lane']/2,math.radians(c['initial']),c['omega'],c['cutoff'],c['dwell'],c['freq'],c['torque'],c['side'],self.phase])
def invoke(content,trace=None):
    proc=subprocess.run([str(BIN)]+([str(trace)] if trace else []),input=content,text=True,capture_output=True)
    if proc.returncode:raise RuntimeError(proc.stderr)
    return list(csv.DictReader(io.StringIO(proc.stdout)))
def run(task,trace=None):
    design,pack,case,s=task
    c=DATA['configs'][design][pack['pill']]
    q=np.array(pack['q'])
    axes=Rotation.from_quat(q[:,[4,5,6,3]]).as_matrix()[:,:,2]
    stream=s.header(c,len(q))
    stream+=''.join(text([*a[:3],*u,0,0,0,0,0,0]) for a,u in zip(q,axes))
    stream+=geometry(design,pack['drum'])+text([c['span'],c['seat'],s.ramp])
    rows=invoke(stream,trace)
    out=[]
    for row in rows:
        r={k:(int(x) if x.lstrip('-').isdigit() else float(x) if k!='status' else x) for k,x in row.items()}
        clean=r['drops']==1 and r['status']=='complete' and r['pinch_ms']<10
        ordered=clean and r['seat']==r['first_lip']==r['exited']
        out.append(dict(design=design,case=case,pill=pack['pill'],seed=pack['seed'],stock=len(q),signature=pack['signature'],
           **asdict(s),**r,clean=int(clean),ordered=int(ordered)))
    assert len(rows)==2 or out[-1]['status']!='complete'
    return out
def batch(tag,tasks,workers=11):
    dest=ROOT/'results'/f'{tag}_{stamp()}.csv'
    print(dest,len(tasks),flush=True)
    # Cache the wall equations before launching worker threads.
    for k,p,_,_ in tasks:geometry(k,p['drum'])
    t=time.monotonic()
    with dest.open('x',newline='') as f,ThreadPoolExecutor(workers) as pool:
        for i,rows in enumerate(pool.map(run,tasks),1):
            if i==1:
                w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader()
            w.writerows(rows);f.flush()
            if i%12==0 or i==len(tasks):print(i,round(time.monotonic()-t,1),flush=True)
    return dest
if __name__=='__main__':
    build()
    for p in PACKS[:1]:
        t=time.monotonic()
        print(run(('G140-L04',p,'test',Setting(us=50))))
        print(time.monotonic()-t)
