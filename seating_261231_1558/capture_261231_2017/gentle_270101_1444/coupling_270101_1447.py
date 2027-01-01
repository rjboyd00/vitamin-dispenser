"""Finite mass and spring-damper connection to an opposed pair of cam followers."""
from screen_270101_1446 import *
def build_coupler():
    code=(folder/'observer_270101_1444.cpp').read_text()
    def sub(key,repl):
        nonlocal code
        assert code.count(key)==1,key
        code=code.replace(key,repl)
    sub('const int *zone,double *table){','const int *zone,double *table,const double*spring,double*statsRail){')
    sub('        // Either rail can move','        double torqueRail=0.;\n        // Either rail can move')
    sub("""            setPosition(4+2*j,radius*sin(v),radius*w*cos(v));
            setPosition(5+2*j,lift*cos(v-b),-lift*w*sin(v-b));""","""
            double loss2=0.;
            for(int component:{0,1}){
                const int id=4+2*j+component, joint=ids[id], dof=m->jnt_dofadr[joint];
                const double pos=component?lift*cos(v-b):radius*sin(v);
                const double jac=component?-lift*sin(v-b):radius*cos(v);
                if(k==0 || !spring[0])setPosition(id,pos,jac*w);
                if(!spring[0])continue;
                const double e=pos-d->qpos[m->jnt_qposadr[joint]], u=jac*w-d->qvel[dof];
                // g mm s^-2. spring in N/mm and damping in N s/mm.
                const double push=(e*spring[0]+u*spring[1])*1.e6;
                d->qfrc_applied[dof]=push;
                torqueRail-=push*jac;
                statsRail[component]=max(statsRail[component],abs(e));
                statsRail[2]=max(statsRail[2],abs(push)*1e-6);
                statsRail[3]+=u*u*spring[1]*dt;
                loss2+=e*e;
            }
            statsRail[4]=max(statsRail[4],sqrt(loss2));""")
    sub('const double ff=halfPrime*omega*omega;',"""const double ff=halfPrime*omega*omega;
            const double controlInertia=inertia;
            // Actual reflected load now comes from two springs. Exclude the rail mass
            // from the shaft ODE. Keep the same feed-forward in the speed controller.
            if(spring[0]){inertia=reflected;load=torqueRail;}""")
    sub('const double request=inertia*(command-omega)','const double request=controlInertia*(command-omega)')
    sub('drive+load-ff','drive+load-(spring[0]?0.:ff)')
    p=folder/'coupled_270101_1447.cpp'
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert p.read_text()==code
    func=engine(p)
    assert p.with_suffix('.dylib').stat().st_mtime>=(folder/'exposure_270101_1444.hpp').stat().st_mtime
    func.argtypes=[*observe.argtypes,ct.c_void_p,ct.c_void_p]
    return func
spring_observe=build_coupler()
class Flexible(Monitor):
    def __init__(self,*args,profile,face,stiffness,mass=12.,ratio=.35):
        super().__init__(*args,profile=profile,face=face)
        m=self.s.model
        assert (m.body_mass[2:4]==10000).all() and (m.body_gravcomp[2:4]==1).all()
        assert m.dof_armature[:4].sum()==0
        self.mass=mass
        self.spring=np.array([stiffness,2*ratio*math.sqrt(mass*stiffness*1e-6)],float)
        self.flex=np.zeros(5)
        if stiffness:
            m.body_mass[2:4]=mass
            mj.mj_setConst(m,self.s.data)
            assert np.allclose(m.dof_M0[:4],mass)
    def solver(self,*args):
        return spring_observe(*args,*[v.ctypes.data for v in (self.zone,self.data,self.spring,self.flex)])
    def trial(self):
        r=super().trial()
        return dict(**r,K_N_mm=self.spring[0],B_Ns_mm=self.spring[1],rail_g=self.mass,
            **dict(zip('error_y_mm error_z_mm link_peak_N link_loss_mJ tracking_mm'.split(),self.flex)))
def compare_motion(job,cls,off,options):
    i=job[0]
    profile=corrected(i)[0] if cls==Narrow else original
    out=[]
    for face,k in options:
        engine=partial(Flexible,face=face,stiffness=k)
        r,=try_all(job,[profile],{i:cls},off,guarded,engine)
        out.append(r)
    assert len({t['pose']for t in out})==1
    return out
def read(stem):
    p,=folder.glob(stem+'_*.csv.gz')
    with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def extreme(job):
    i=job[0]
    off=173000000 if i in E else 121000000 if i in C else 146000000
    return compare_motion(job,Narrow,off,[(ref,0),(damped,0),(ref,6),(damped,6)])
def key(r):return int(r['case']),r['load'],int(r['rep'])
def chosen():
    records=read('resized')
    assert len(records)==612
    # Predefined replay rules for this diagnostic. Three categories can overlap.
    return [r for r in records if float(r['any_peak_N'])>=5 or r['pinch_flag']=='True' or r['shape']=='softgel']
if __name__=='__main__':
    jobs=[(*key(r),us,1)for r in chosen()for us in (62.5,31.25,15.625)]
    np.random.default_rng(427589).shuffle(jobs)
    run_batch(jobs,folder/'extreme_270101_1447.csv.gz',extreme,4)
