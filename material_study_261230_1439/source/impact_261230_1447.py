"""Measure first drum contact in the assembled feeder. Stop after the 8 ms observation.
The instrument is compiled separately so production trajectories cannot change.
"""
from compare_261230_1443 import *
from tempfile import TemporaryDirectory
HEADER='contacts_261230_1440.hpp'
RIG='rig_261230_1440.cpp'
PROBE=r"""
    int sample=-1, hitStep=0, patch=0;
    V refN,refP;
    double speed=0,initialGap=0,lift=0,lift2=0,lift4=0;
    void observe(){
        if(sample>=0){
            auto &a=b[sample];
            Frame y{cos(theta),sin(theta)};
            // Minimum signed separation of the entire capsule from the initial
            // contact tangent, expressed in the drum frame as the drum turns.
            double gap=dot(y.local(a.x)-refP,refN)-p.h*abs(dot(y.local(a.u),refN))-p.r;
            lift=max(lift,gap);
            int steps=it-hitStep+1;
            if(steps==lround(.002/p.dt))lift2=lift;
            if(steps==lround(.004/p.dt))lift4=lift;
            if(steps<lround(.008/p.dt))return;
        }else if(it<lround(1.30/p.dt))return;
        cerr<<setprecision(15)<<"particle,zone,t_s,incoming_mm_s,initial_gap_mm,lift2_mm,lift4_mm,lift8_mm\n"
            <<sample<<','<<patch<<','<<(hitStep-1)*p.dt<<','<<speed<<','<<initialGap<<','<<lift2<<','<<lift4<<','<<lift<<'\n'<<flush;
        exit(0);
    }
"""
ON_HIT=r"""
        if(rot && sample<0){
            Frame y{cos(theta),sin(theta)};
            refN=y.local(n);
            refP=y.local(hit.p+n*(hit.overlap*.5));
            sample=i; hitStep=it; patch=zone; speed=-vn;
            initialGap=dot(y.local(a.x)-refP,refN)-p.h*abs(dot(y.local(a.u),refN))-p.r;
        }
"""
def executable(directory):
    src=ROOT/'source'
    h=(src/HEADER).read_text()
    f=(src/RIG).read_text()
    def insert(s,key,addition):
        assert s.count(key)==1
        return s.replace(key,key+addition)
    h=insert(insert(h,'struct ContactModel {',PROBE),'if(fn<=0)return;',ON_HIT)
    f=insert(f,'integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);','observe();')
    f='#include <iomanip>\n#include <cstdlib>\n'+f
    (directory/HEADER).write_text(h)
    (directory/RIG).write_text(f)
    program=directory/'instrument'
    subprocess.run(['c++','-std=c++17','-O3',str(directory/RIG),'-o',str(program)],check=True)
    return program
def first_contact(task,program):
    design,pack,name,s=task
    c=DATA['configs'][design][pack['pill']]
    q=np.array(pack['q'])
    axes=Rotation.from_quat(q[:,[4,5,6,3]]).as_matrix()[:,:,2]
    content=s.header(c,len(q),turns=2)+''.join(text([*a[:3],*u,0,0,0,0,0,0]) for a,u in zip(q,axes))
    content+=geometry(design,pack['drum'])+s.laws()+text([c['span'],c['seat'],s.ramp])
    out=subprocess.run([str(program)],input=content,capture_output=True,text=True,check=True)
    r,=csv.DictReader(io.StringIO(out.stderr))
    assert 'lift8_mm' in r,r
    if r['particle']=='-1':
        for k in ('t_s','incoming_mm_s','initial_gap_mm','lift2_mm','lift4_mm','lift8_mm'):r[k]=''
    return dict(pill=pack['pill'],seed=pack['seed'],signature=pack['signature'],case=name,us=s.us,**r)
if __name__=='__main__':
    arms={k:choices()[k] for k in ('reference','drum_damped','drum_smooth','drum_elastic')}
    tasks=trials(arms,HOLD,[12.5])
    for _,p,_,_ in tasks:geometry(BASE,p['drum'])
    path=ROOT/'validation'/f"bounce_{stamp()}.csv"
    print(path,len(tasks),flush=True)
    with TemporaryDirectory() as tmp:
        app=executable(Path(tmp))
        with path.open('x',newline='') as f,ThreadPoolExecutor(5) as pool:
            for i,r in enumerate(pool.map(lambda x:first_contact(x,app),tasks)):
                if i==0:w=csv.DictWriter(f,fieldnames=r);w.writeheader()
                if i%len(arms)==0:control=r
                for key in ['signature','particle','zone','t_s','incoming_mm_s','initial_gap_mm']:
                    assert r[key]==control[key],(key,r,control)
                w.writerow(r);f.flush()
    print('All first-contact states matched',flush=True)
