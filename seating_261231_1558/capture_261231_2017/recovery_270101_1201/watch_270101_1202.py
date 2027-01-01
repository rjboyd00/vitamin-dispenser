"""Bounded, timer-only recovery on the same extended-roller feeder, with no added observation."""
from rollers_270101_1135 import *
from forces_270101_0148 import render as original
import mujoco,subprocess,sys,json
HERE=Path(__file__).resolve().parent
batch.ROOT=HERE
def build():
    src=original()
    def insert(key,code):
        nonlocal src
        assert src.count(key)==1
        src=src.replace(key,key+code)
    insert('static thread_local int action=0;',r"""
static thread_local double at13=1.25,lift13=0.,slow13=0.,swap13=0.,period13=.42,stats13[12];
static thread_local double *record13=nullptr;
extern "C" void save13(double *p){record13=p;}
extern "C" void select13(double onset,double mm,double brake,double spin,double interval){
    at13=onset;lift13=mm;slow13=brake;swap13=spin;period13=interval;
}
extern "C" void metrics13(double *r){copy_n(stats13,12,r);}
""")
    insert('bool block=false,approved=false;',r"""
    fill_n(stats13,12,0.);
    int count13=0;
    double begin13=-10.;
    stats13[0]=-1.;
""")
    insert('const bool stopped=enabled&&elapsed>=0.;',r"""
        // The first timeout is measured from the end of settling, then rearmed on every request.
        // A started cam stroke finishes smoothly. No new stroke once the pocket has tripped.
        if(!settling && k0<0 && (lift13>0 || slow13>0 || swap13!=0) && k%every==0
            && runTime+1.e-9>=at13+period13*count13){
            begin13=time;count13++;
            if(stats13[0]<0.)stats13[0]=runTime;
            stats13[1]=count13;
        }
        const double u13=time-begin13;
        double ramp13=0.;
        if(u13>=0. && u13<.280){
            double w=clamp(min(u13,.280-u13)/.08,0.,1.);
            ramp13=.5*(1.-cos(PI*w));
            if(k0<0 && slow13>0.)targetSpeed*=1.-slow13*ramp13;
        }
""")
    insert('if(stopped&&stopwheel)target=0.;',r"""
            if(ramp13>0.){
                // Light, one-sided spring below the existing vertical slide. Only push upwards.
                double force=lift13>0.?clamp(.032*(lift13*ramp13-max(0.,z)),0.,.080):0.;
                d->qfrc_applied[14]+=1.e6*force;
                if(swap13!=0.)target=(1.-ramp13)*target+swap13*ramp13*p[14];
                stats13[2]=max(stats13[2],force);
                stats13[3]+=dt*max(0.,force*v)*.001;
                stats13[4]=max(stats13[4],z);
                stats13[5]=max(stats13[5],abs(v));
                if(k0>=0)stats13[6]+=dt;
            }
            stats13[7]=max(stats13[7],z);
            stats13[8]=min(stats13[8],z);
            stats13[9]=max(stats13[9],abs(d->qvel[15]));
            stats13[10]=max(stats13[10],abs(target));
            stats13[11]=max(stats13[11],abs(drive.omega));
""")
    insert('mj_step(m,d);',r"""
        if(record13 && k%every==0 && k/every<4300){
            double *w=record13+7*m->nbody*(k/every);
            for(int j=0;j<m->nbody;j++){
                copy_n(d->xpos+3*j,3,w+7*j);
                copy_n(d->xquat+4*j,4,w+7*j+3);
            }
        }
""")
    return src
lib=Path(mujoco.__file__).parent
dest=Path(__file__).resolve().with_suffix('.dylib')
if not dest.exists():
    subprocess.run(['/usr/bin/clang++','-std=c++17','-pipe','-O3','-dynamiclib','-I'+str(lib/'include'),'-x','c++','-','-x','none',str(lib/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(lib),'-o',str(dest)],input=build(),text=True,check=True)
rec=ct.CDLL(str(dest))
for key in ('brakes','beginning','ending','pilot','configure','history','cam','instrument','get_events','initialize','metrics','trace','optical','opticalStats','channels','wheel','schedule','observe','do_what','measured'):
    prior=getattr(drv11,key);f=getattr(rec,key);f.restype=prior.restype;f.argtypes=prior.argtypes
rec.select13.argtypes=[ct.c_double]*5;rec.select13.restype=None
for f in (rec.metrics13,rec.save13):f.argtypes=[ct.c_void_p];f.restype=None
stage.camlib=mod.drv=core.sim=core9.drv=cm.drv=base10.s9=measured.probe=joined.driver=rec
seat.driver=rec.pilot
fields='onset_s pulses_requested up_N work_J peak_mm speed_mm_s overlap_s roller_high roller_low spin_peak target_peak crank_peak'.split()
@dataclass(frozen=True)
class Recover(Roller):
    onset:float=1.25
    stroke_mm:float=0.
    pause:float=0.
    spin_override:float=0.
    period:float=.42
    def simulate(self,q,l,stress):
        rec.select13(self.onset,self.stroke_mm,self.pause,self.spin_override,self.period)
        old=q.run
        def measure(*args,**kw):
            row,t=old(*args,**kw)
            arr=np.empty(12);rec.metrics13(arr.ctypes.data)
            row.update({'obs_13_'+k:round(float(v),9)for k,v in zip(fields,arr)})
            row['obs_13_wait']=row['wait']
            row['obs_13_trajectory']=hashlib.sha256(t.tobytes()).hexdigest()[:20]
            # The first onset is synchronized to a 1 ms tick in all arms.
            cut=round((row['wait']+self.onset)*1000)
            row['obs_13_before']=hashlib.sha256(t[:cut].tobytes()).hexdigest()[:20]
            assert arr[2]<=.0800001 and arr[7]<24.2 and arr[8]>-.28
            return row,t
        q.run=measure
        try:return super().simulate(q,l,stress)
        finally:rec.select13(1.25,0.,0.,0.,.42)
def design(key,**kw):return Recover(**{**vars(rollers[0]),'name':key,**kw})
baseline=design('long')
arms=[baseline,design('pause',pause=1.),design('lift',stroke_mm=3.0),design('rest_lift',pause=1.,stroke_mm=3.0),
      design('spin',spin_override=-1.),design('full',pause=1.,stroke_mm=3.,spin_override=-1.)]
def screen(job):
    rows=evaluate(job,arms)
    prefix={r['obs_13_before'] for r in rows if r['cmd']==1}
    assert len(prefix)==1,job
    return rows
if __name__=='__main__':
    if 'test' in sys.argv:
        for seed in (601,602):
            for r in screen((9013,'pile',seed,125)):
                if r['cmd']==1:print(seed,r['variant'],r['outcome'],r['obs_13_pulses_requested'],r['obs_13_peak_mm'],r['obs_13_before'],r['obs_13_trajectory'])
    else:sweep('timer_270101_1201.csv.gz',screen,grid(125,[601,602,603]),5)

