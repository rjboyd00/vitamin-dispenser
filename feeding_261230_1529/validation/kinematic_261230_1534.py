"""Check motion derivatives and moving-wall contacts against an independent relative-frame probe."""
from pathlib import Path
import sys,csv,subprocess,numpy as np,tempfile
from itertools import product
from datetime import datetime
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.path.insert(0,str(SRC))
sys.dont_write_bytecode=True
from model_261230_1440 import DATA,Setting,solid,text

CODE=r"""
#define main feeder_main
#include "drive_261230_1531.cpp"
#undef main

int main(){
    int count; cin>>count;
    cout<<setprecision(17);
    while(count--){
        Rig r;
        r.read(cin);
        double t,a;
        int group,probe;
        cin>>r.freq>>r.ry>>r.rz>>r.phase>>r.lift>>r.push>>r.control>>r.releaseTime>>t>>group>>probe;
        if(!cin)return 2;
        r.activeMask=1u<<group;
        double eps=1e-7;
        r.offsets(t-eps);
        V x0=r.pos[group];
        r.offsets(t+eps);
        V x1=r.pos[group];
        r.offsets(t);
        V v=r.vel[group],x=r.pos[group];
        V dv=v-(x1-x0)*(.5/eps);
        auto &g=r.walls[0];auto &b=r.b[0];
        if(probe){
            g.group=group;
            g.padding=group<=2?max(abs(r.ry),abs(r.rz)):(group==3?r.lift:r.push);
            b.v+=v;b.x+=x;
            V h=b.u*r.p.h;
            r.nearby[0][0].update(r.walls,0,b.x,h,r.fullRadius);
        }
        r.integrate(V{},0);
        auto write=[](V a){cout<<' '<<a.x<<' '<<a.y<<' '<<a.z;};
        cout<<sqrt(sq(dv));
        write(x);write(v);write(b.F);write(b.T);
        cout<<' '<<r.peakContact[1]<<' '<<r.peakPad<<' '<<b.seen[0]<<'\n';
    }
}
"""
def main():
    config=DATA['configs']['G140-L04']['size00']
    s=Setting(us=12.5,zones='12345678',pad_e=.4,pad_mu=.23,pad_k=8000)
    floor=solid(list(product([-50,50],[-50,50],[-10,0])),0,59)
    wall=solid(list(product([-50,50],[-10,0],[-50,50])),0,59)
    body_z=text([0,0,config['length']/2-.001,0,0,1,0,150,-250,0,0,0])
    body_y=text([0,config['length']/2-.001,0,0,1,0,0,-250,150,0,0,0])
    jobs=[];header=s.header(config,1,mode=1)
    labels=[]
    for hz,ry,rz,phase,lift,push,delay in [(5,1.25,2,-1,4,2,0),(8,-1.5,1.5,-1,3,2,1),(6,2,1,1,4,3,1)]:
        for t,k in product([.01,.023,.031,.05,.08,.112,.13,.145,.167,.194,.22,.274,.282,.319],range(1,5)):
            labels.append(dict(hz=hz,ry=ry,rz=rz,phase=phase,lift=lift,push=push,delay=delay,release_s=.1,t=t,group=k))
            for probe in [0,1]:
                body,plate=(body_y,wall) if k==4 else (body_z,floor)
                jobs.append(header+body+text([1])+plate+s.laws()+text([*labels[-1].values(),probe]))
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        f=Path(d)/'probe.cpp';f.write_text(CODE)
        app=Path(d)/'probe'
        subprocess.run(['c++','-std=c++17','-O3','-I',str(SRC),str(f),'-o',str(app)],check=True)
        out=subprocess.run([str(app)],input=text([len(jobs)])+''.join(jobs),text=True,capture_output=True,check=True)
    points=np.array([[float(v) for v in r.split()] for r in out.stdout.splitlines()]).reshape(len(labels),2,16)
    data=[]
    for label,(fixed,moving) in zip(labels,points,strict=True):
        k=label['group']
        assert fixed[-1]==1 and moving[-1]==2+k
        assert fixed[-3]>0 and moving[-3]==moving[-2] and fixed[-2]==0
        data.append(dict(**label,dy=moving[2],dz=moving[3],vy=moving[5],vz=moving[6],
            velocity_error_mm_s=moving[0],force_error_N=1e-6*np.max(abs(fixed[7:10]-moving[7:10])),
            torque_error_N_mm=1e-6*np.max(abs(fixed[10:13]-moving[10:13]))))
    for k,tol in [('velocity_error_mm_s',1e-5),('force_error_N',1e-10),('torque_error_N_mm',1e-10)]:
        peak=max(r[k] for r in data)
        print(k,peak)
        assert peak<tol
    path=HERE/datetime.now().strftime('motion_probes_%y%m%d_%H%M.csv')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    print(len(data),path)
if __name__=='__main__':main()
