// Local cassette coordinates from vertical gravity frame. One through-beam, full convex meshes.
// Kinematics and load criteria follow shims_261231_2022.cpp, extended to 2--5 distinct bodies.
#include <mujoco/mujoco.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
using namespace std;
constexpr double PI=3.141592653589793, S=0.39073112848927377, C=0.92050485345244037;
struct Vec{double x,y,z;};
struct Bounds {
    Vec lo{1e5,1e5,1e5},hi{-1e5,-1e5,-1e5};
    void add(const Vec&p) {
        lo.x=min(lo.x,p.x); lo.y=min(lo.y,p.y); lo.z=min(lo.z,p.z);
        hi.x=max(hi.x,p.x); hi.y=max(hi.y,p.y); hi.z=max(hi.z,p.z);
    }
};
static thread_local int covered=0;
struct Body {
    Vec v[2048]; Bounds b;
    int mesh=0;
    double seam=-1e5;
    void project(const mjModel*m,const mjData*d,int g,double D){
        b=Bounds(); seam=-1e5;
        mesh=m->geom_dataid[g];
        const double* a=d->geom_xmat+9*g;
        const double* p=d->geom_xpos+3*g;
        auto u=m->mesh_vert+3*m->mesh_vertadr[mesh];
        for(int j=0;j<m->mesh_vertnum[mesh];j++,u+=3){
            double x=p[0]+a[0]*u[0]+a[1]*u[1]+a[2]*u[2];
            double y=p[1]+a[3]*u[0]+a[4]*u[1]+a[5]*u[2]+12.675;
            double z=p[2]+a[6]*u[0]+a[7]*u[1]+a[8]*u[2]-24.;
            seam=max(seam,y);
            v[j]={x,C*y-S*z-D,S*y+C*z};
            b.add(v[j]);
        }
    }
    // Barycentric intersection of the X-axis segment through (Y,Z) with each face.
    bool beam(const mjModel*m,double y,double z,double width) const {
        if(y<b.lo.y||y>b.hi.y||z<b.lo.z||z>b.hi.z)return false;
        bool left=false,right=false;
        const int* f=m->mesh_face+3*m->mesh_faceadr[mesh];
        for(int j=0;j<m->mesh_facenum[mesh];j++,f+=3) {
            auto a=v[f[0]],b=v[f[1]],c=v[f[2]];
            double by=b.y-a.y,bz=b.z-a.z,cy=c.y-a.y,cz=c.z-a.z;
            double det=by*cz-bz*cy;
            if(abs(det)<1e-14)continue;
            double l=((y-a.y)*cz-(z-a.z)*cy)/det;
            double h=((z-a.z)*by-(y-a.y)*bz)/det;
            if(l< -1.e-10||h< -1.e-10||l+h>1.+1.e-10)continue;
            double hit=a.x+l*(b.x-a.x)+h*(c.x-a.x);
            if(abs(hit)<=width/2)return true;
            left |= hit< -width/2;right |= hit>width/2;
            if(left&&right){covered++;return true;}
        }
        return false;
    }
};
static thread_local double startup=0,rate=18,driveGain=1;
static thread_local double logs[22];
extern "C" void configure(double s,double f,double g){startup=s;rate=f;driveGain=g;}
extern "C" void history(double* p){copy_n(logs,22,p);}
static thread_local double brake=0.,rewindBy=0.,phaseClock=0.,finalClock=0.,beginClock=0.;
static thread_local bool brakeRoller=false;
extern "C" void brakes(double ramp,double back,int both){
    brake=ramp;rewindBy=back;brakeRoller=both;phaseClock=0.;
}
extern "C" double ending(){return finalClock;}
extern "C" double beginning(){return beginClock;}
static thread_local double reports[1024][11];
static thread_local int used;
extern "C" int get_events(double *p){copy_n(&reports[0][0],11*used,p);return used;}
static thread_local double openAt=.81, liftAt=.906, feedDelay=0., prof[43],raiseBy=0.,softPad=1.,floatBias=.005,dragScale=1.;
static thread_local int extra=0;
extern "C" void cam(double op,double lift,double pause,double height,double load,double idle,double drag,int mode){
    openAt=op;liftAt=lift;feedDelay=pause;raiseBy=height;softPad=load;floatBias=idle;dragScale=drag;extra=mode;
}
extern "C" void instrument(double *answer){copy_n(prof,43,answer);}
// Rotor state persists through reset and subsequent commands. Units g, mm, s, N, N mm.
struct Shaft {
    double T,k,c,J,axis,omega,freeSpeed,power,stop,margin;
};
static thread_local Shaft drive;
static thread_local double diag[32];
static thread_local double *record=nullptr;
extern "C" void initialize(double torque,double stiffness,double damping,double J,double top,double power,double stop){
    drive={torque,stiffness,damping,J,0.,0.,top,power,stop,0.};
}
extern "C" void metrics(double*dest){copy_n(diag,32,dest);}
extern "C" void trace(double*dest){record=dest;}
// Per-build channel offsets, contrast, thresholds, latency and intermittent misses.
static thread_local const double *optics=nullptr;
static thread_local double *scanlog=nullptr;
static thread_local int pairid=0;
constexpr double lenses[][2]={{.53,.96},{.53,.80},{.53,.70},{.42,.66},{.42,.56},{.53,.62}};
extern "C" void channels(int which,double* history){pairid=which;scanlog=history;}
static thread_local double optStats[10];
extern "C" void optical(const double* conf){optics=conf;}
extern "C" void opticalStats(double*out){copy_n(optStats,10,out);}
static thread_local double ratioWheel=0,strokeGate=1.50,spin=0;
static thread_local int kind=0;
static thread_local double* dyn=nullptr;
extern "C" void wheel(int mode,double ratio,double stroke,double* log){
    kind=mode;ratioWheel=ratio;strokeGate=stroke;dyn=log;
}
static thread_local double lag_s=-1.,backturn=0.;
static thread_local int coast=0,stopwheel=0;
extern "C" void schedule(double seconds,double turns,int freewheel,int stop){
    lag_s=seconds;backturn=turns;coast=freewheel;stopwheel=stop;
}
static thread_local double obs[32];
extern "C" void observe(double* out){copy_n(obs,32,out);}
static thread_local double late[24][40];
static thread_local int action=0;
static thread_local double span16=.090, floor16[7];
extern "C" void duration16(double t){span16=t;}
extern "C" void report16(double *out){copy_n(floor16,7,out);}
static thread_local double at13=1.25,lift13=0.,slow13=0.,swap13=0.,period13=.42,stats13[12];
static thread_local double *record13=nullptr;
extern "C" void save13(double *p){record13=p;}
extern "C" void select13(double onset,double mm,double brake,double spin,double interval){
    at13=onset;lift13=mm;slow13=brake;swap13=spin;period13=interval;
}
extern "C" void metrics13(double *r){copy_n(stats13,12,r);}

extern "C" void do_what(int act){action=act;}
extern "C" void measured(double* z){copy_n(&late[0][0],24*40,z);}
extern "C" int pilot(mjModel*m,mjData*d,const double*p,const int*group,double*o,double*tr,int max_frames) {
    // Pose is set from the archived launch by the caller.
    fill_n(prof,43,0.);prof[0]=prof[1]=prof[2]=-1.;prof[5]=-999.;prof[14]=-1.;prof[16]=-999.;
    used=0;fill_n(logs,22,0.);logs[0]=-1.;logs[10]=-1.;covered=0;int n=lround(p[0]);
    const double initialTime=d->time;
    fill_n(optStats,10,0.);
    // Only the mechanical body tracker uses a body index. It is never available to the detector.
    int triggerRing[5]={-1,-1,-1,-1,-1},pulseRing[2]={0,0};
    double bladeRing[4]={1.,1.,1.,1.};
    auto datum=[&](int id,int col){return optics?optics[id*6+col]:0.;};
    auto state=[&](int id,int tick,int sample){
        return optics?optics[96+((tick%4300)*16+id)*2+sample]:0.;
    };
    auto test=[&](int id,int tick,double light){
        if(!optics)return light>=.5;
        double signal=light*datum(id,2)+.025*state(id,tick,0);
        if(state(id,tick,1)<datum(id,5)){optStats[0]++;return false;}
        return signal>=datum(id,3);
    };
    const int prior=int(p[28]);
    fill_n(diag,32,0.); diag[26]=diag[27]=diag[28]=diag[29]=diag[30]=100.;
    if(!prior)drive.axis=drive.omega=drive.margin=0.;
    diag[0]=drive.axis;diag[1]=drive.omega;
    double priorY=0.,priorZ=0.;
    if(drive.T>0&&brake>0)return -13;
    const double carried=prior?phaseClock:0.;
    const bool hold=openAt>1.15;int idleClosed=0,idleOpen=0,firstOther=-1;double best=-999.;int sunk=prior,darkLength=0,clearLength=0,pulses=0;
    bool activeBand=false,resetting=false;
    o[64]=prior;o[69]=-1;o[70]=-1;o[76]=-1;
    const bool roll=p[14]!=0, floating=p[15]!=0;
    const int offset=roll?16:14;
    if(n<1||n>24||m->nq!=offset+7*n||m->nv!=offset+6*n)return -12;
    const double L=p[1],W=p[2],H=p[3],h=p[4],D=3*L+6,press=p[5],stroke=p[6],bottom=p[7];
    const double dt=m->opt.timestep;
    const int every=lround(.001/dt), tmax=lround((2.2+p[24])/dt), poll=(int(p[8]*8)%8)*every/8;
    int ng=m->ngeom-n;
    vector<Body> pieces(n);
    fill_n(&late[0][0],24*40,0.);
    int label[512]={};
    if(ng>480)return -19;
    for(int g=0;g<ng;g++){
        if(group[g]==4){
            const char* name=mj_id2name(m,mjOBJ_GEOM,g);
            bool left=false,neck=false;
            for(auto c=name;*c;c++){if(*c=='-')left=true;if(*c=='n')neck=true;}
            label[g]=2-left+2*neck;
        }else if(group[g]==7)label[g]=5;
        else if(group[g]==14)label[g]=6;
        else if(group[g]==5)label[g]=7;
        else if(group[g]==6)label[g]=9;
    }
    for(int g=ng;g<m->ngeom;g++)label[g]=8;
    const int change=tmax-lround(.350/dt);
    for(int j=0;j<n;j++){
        int mesh=m->geom_dataid[ng+j];
        if(mesh<0||m->mesh_vertnum[mesh]>2048)return -13;
    }
    int times[24][3]={};int dwell[24]={},mask[24]={},hit=-1,k0=-1;
    o[2]=-1; o[3]=-1; o[7]=-1; o[8]=-1; o[9]=-1; o[18]=-1; o[25]=-1e5;
    o[30]=-1; o[31]=-1; o[33]=-1; o[35]=-1; o[36]=-1;
    o[39]=-1;
    const double delay=p[21]; // negative disables watching
    double abortAt=10.,reverseUntil=-1.;
    int darkRun=0;
    o[60]=-1;o[62]=-1;
    bool beyond[24]={};
    o[51]=-1;o[52]=-1;
    bool had_seat=false;
    double lastTop[24]={};
    bool began[24]={};
    // Low mask bits encode reasons for the inhibit. Sample across all silhouettes, without body labels.
    int flags=0,samples=0;
    fill_n(obs,32,0.);
    obs[0]=obs[1]=obs[2]=obs[3]=obs[4]=obs[5]=obs[16]=obs[18]=obs[20]=obs[21]=obs[23]=-1.;
    const int fingerA=mj_name2id(m,mjOBJ_GEOM,"finger-1");
    const int fingerB=mj_name2id(m,mjOBJ_GEOM,"finger1");
    bool block=false,approved=false;
    fill_n(stats13,12,0.);fill_n(floor16,7,0.);
    int count13=0;
    double begin13=-10.;
    stats13[0]=-1.;

    int closure=0,open=0;
    o[40]=-1; o[41]=-1; o[49]=-1;
    // Coordinates reconstructed from the two actual side plates at rest.
    int guide=mj_name2id(m,mjOBJ_GEOM,"side1");
    const double* side=m->geom_pos+3*guide;
    const double* q=m->geom_quat+4*guide;
    double cosine=1-2*q[3]*q[3],sine=2*q[0]*q[3];
    double bound=side[0]*cosine+side[1]*sine-m->geom_size[3*guide];
    const bool sideways=p[9]>.5;
    const int sense=int(p[10]);
    double phase_y=p[11],phase_z=p[12],attenuation=p[13];
    for(int k=0;;k++) {
        double time=k*dt,runTime=max(0.,time-p[24]),a=2*PI*18*(runTime+p[30]),phase=115*PI/180;
        const bool settling=time+dt*.5<p[24];
        if(prior&&feedDelay>0&&brake>0)runTime=max(0.,time-feedDelay);
        // Integral of a raised cosine speed command. No phase jump between consecutive commands.
        double age=runTime+p[30], driveTime=age, rpmFraction=1.;
        if(startup>0){
            double h=min(age/startup,1.);
            rpmFraction=.5*(1-cos(PI*h));
            driveTime=age-.5*startup*(h+sin(PI*h)/PI);
        }
        double ratio=1.;
        if(brake>0){
            double coast=0.,back=0.,rev=0.;
            // Smooth start after each stopped cycle. Preserve the initial motor command.
            double acc=prior?.05:startup;
            double v=acc>0?min(runTime/acc,1.):1.;
            double speed=.5*(1-cos(PI*v));
            double lag=.5*acc*(v+sin(PI*v)/PI);
            if(k0>=0){
                double tstop=(k-k0)*dt;
                // Multiply the acceleration ramp by the brake when the next piece already blocks the beam.
                double w=min(1.,tstop/brake);
                ratio=.5*(1+cos(PI*w));
                if(rewindBy>0){
                    double b=clamp((tstop-brake)/.065,0.,1.);
                    back=rewindBy/rate*.5*(1-cos(PI*b));
                    rev=rewindBy/rate*(.5*PI/.065)*sin(PI*b);
                }
                // Integrate the product analytically for non-overlapping ramps. Otherwise use a trapezoid.
                double onset=k0*dt-p[24]-(prior?feedDelay:0.);
                if(onset<acc){
                    double previous=max(0.,runTime-dt),vp=acc>0?min(previous/acc,1.):1.;
                    double fp=.5*(1-cos(PI*vp)),rp=.5*(1+cos(PI*min(1.,(tstop-dt)/brake)));
                    driveTime=finalClock+dt*.5*(fp*rp+speed*ratio);
                    if(rewindBy>0){
                        double u=clamp((tstop-dt-brake)/.065,0.,1.);
                        driveTime-=back-rewindBy/rate*.5*(1-cos(PI*u));
                    }
                }else{
                    coast=tstop-.5*brake*(w+sin(PI*w)/PI);
                    driveTime=carried+runTime-lag-coast-back;
                }
            }else driveTime=carried+runTime-lag;
            rpmFraction=speed*ratio-rev;
        }
        if(rate!=18||startup>0||brake>0)a=2*PI*rate*driveTime;
        if(k==0)beginClock=driveTime;
        finalClock=phaseClock=driveTime;
        const int mode=int(p[26]);
        if(p[25]>0){
            // Initialization only. Full gravity for the last 200 ms and throughout motor travel.
            double u=clamp(time/p[25],0.,1.);
            m->opt.gravity[2]=-9810.*(.04+.96*u*u*(3-2*u));
        }
        double loadTorque=0.,motorTorque=0.,maxDiff=0.,maxForce=0.;
        for(int j=0;j<2;j++){
            double y=d->qpos[j*2],z=d->qpos[j*2+1];
            // Separating planes for the front gap, rear teeth, sliding tail, floor and rear cap.
            double gap[5]={3.05-y,3.05+y,(1.327674+.16*y-z)/sqrt(2.0256),1.6+z,3.9+y};
            for(int g=0;g<5;g++)diag[26+g]=min(diag[26+g],gap[g]);
        }
        double targetSpeed=settling?0.:2*PI*rate*rpmFraction;
        const bool enabled=lag_s>=0.;
        const double elapsed=k0>=0?(k-k0)*dt-lag_s:-1.;
        const bool stopped=enabled&&elapsed>=0.;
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

        if(enabled && prior && time<.06)targetSpeed*=.5*(1.-cos(PI*time/.06));
        if(stopped){
            // Reverse by a bounded speed pulse. A real motor may fall short of the requested angle.
            double u=clamp((elapsed-.035)/.07,0.,1.);
            targetSpeed=-backturn*PI*PI/.07*sin(PI*u);
        }
        if(drive.T==0.){
        for(int j=0;j<2;j++){
            double v=a+PI*j;
            d->qpos[2*j]=2.7*driveGain*sin(v); d->qvel[2*j]=2.7*driveGain*2*PI*rate*cos(v)*rpmFraction;
            d->qpos[2*j+1]=1.25*cos(v-phase);d->qvel[2*j+1]=-1.25*2*PI*rate*sin(v-phase)*rpmFraction;
        }
        if(settling)for(int j=0;j<4;j++)d->qvel[j]=0.;
        }else{
            // Two followers driven by the same shaft. Apply the opposite generalized torque via virtual work.
            // The actual rails retain their integrated poses. No clipping and no prescribed motion.
            for(int j=0;j<2;j++){
                double u=drive.axis+PI*j;
                double pos[2]={2.7*driveGain*sin(u),1.25*cos(u-phase)};
                double arm[2]={2.7*driveGain*cos(u),-1.25*sin(u-phase)};
                for(int h=0;h<2;h++){
                    int b=2*j+h;
                    double diff=pos[h]-d->qpos[b],v=arm[h]*drive.omega-d->qvel[b];
                    double force=drive.k*diff+drive.c*v;
                    d->qfrc_applied[b]=1.e6*force;
                    maxDiff=max(maxDiff,abs(diff));maxForce=max(maxForce,abs(force));
                    loadTorque+=force*arm[h];
                }
            }
            if(kind){
                // Slip clutch approximation. Return transmitted torque to the common drive.
                const double target=ratioWheel*drive.omega;
                spin=ratioWheel?clamp(.00042*(target-d->qvel[15]),-.018,.018):0.;
                loadTorque+=ratioWheel*spin;
            }
            // Symmetric current limit and an ideal speed controller with a linear back-EMF envelope.
            double upper=drive.T*clamp(1.-drive.omega/drive.freeSpeed,0.,1.);
            double lower=-drive.T*clamp(1.+drive.omega/drive.freeSpeed,0.,1.);
            double rawTorque=drive.power*(targetSpeed-drive.omega);
            motorTorque=clamp(rawTorque,lower,upper);
            if(stopped&&coast&&elapsed>.035)motorTorque=clamp(-.006*drive.omega,lower,upper);
            if(drive.stop>0 && k0>=0 && (k-k0)*dt>drive.stop)motorTorque=clamp(-drive.power*drive.omega,lower,upper);
            diag[2]=drive.axis;diag[3]=drive.omega;
            diag[4]=max(diag[4],maxDiff);diag[5]=max(diag[5],maxForce);
            diag[6]=max(diag[6],abs(loadTorque));diag[7]=max(diag[7],abs(motorTorque));
            diag[8]=max(diag[8],abs(motorTorque*drive.omega)*.001);
            if(!settling){
                diag[9]+=dt;
                diag[10]+=abs(rawTorque-motorTorque)>1.e-6?dt:0.;
                diag[11]+=targetSpeed*dt;
                diag[12]+=drive.omega*dt;
                diag[13]+=max(0.,motorTorque*drive.omega)*.001*dt;
                drive.margin=(targetSpeed>.95*2*PI*rate&&drive.omega<.25*targetSpeed)?drive.margin+dt:0.;
                diag[14]=max(diag[14],drive.margin);
                diag[15]=max(diag[15],abs(d->qpos[0]+d->qpos[2]));
                diag[16]=max(diag[16],abs(d->qpos[1]+d->qpos[3]));
                if(targetSpeed>.95*2*PI*rate)diag[17]=max(diag[17],abs(drive.omega-targetSpeed));
            }
            drive.omega+=dt*1.e6*(motorTorque-loadTorque)/drive.J;
            drive.axis+=dt*drive.omega;
            diag[18]=drive.axis;diag[19]=drive.omega;
            if(!isfinite(drive.axis)||abs(drive.omega)>2000||maxDiff>5)return -16;
        }
        if(record&&k%every==0&&k/every<max_frames){
            double*ff=record+12*(k/every);
            ff[0]=time;ff[1]=drive.T>0?diag[2]:a;ff[2]=drive.T>0?diag[3]:targetSpeed;
            ff[3]=targetSpeed;ff[4]=loadTorque;ff[5]=motorTorque;
            copy_n(d->qpos,4,ff+6);ff[10]=maxDiff;ff[11]=maxForce;
        }
        double t=k0<0?-1.:(k-k0)*dt;
        auto move=[&](int j,double from,double interval,double delta){
            double u=clamp((t-from)/interval,0.,1.);
            if(resetting){
                double start=j==0?.972:(j==3?.660:.757);
                double span=j==0?.105:(j==3?.090:.040);
                u=clamp((t-start)/span,0.,1.);
                d->qpos[4+j]=delta*.5*(1+cos(PI*u));d->qvel[4+j]=-delta*PI*.5*sin(PI*u)/span;
            }else{
                d->qpos[4+j]=delta*.5*(1-cos(PI*u));d->qvel[4+j]=delta*PI*.5*sin(PI*u)/interval;
            }
        };
        move(0,press+.030,.19-press,-stroke*dragScale);
        if(!floating&&t<press){d->qpos[5]=0;d->qvel[5]=0;}
        double rise=clamp((t-press)/.018,0.,1.);
        d->qfrc_applied[5]=-.10*500000*(1-cos(PI*rise))-1700*d->qvel[5];
        if(floating){
            // Vertical float under light preload, followed by a 0.075 N hold command.
            double v=d->qvel[5];
            d->qfrc_applied[5]=1e6*(-floatBias-.035*softPad*(1-cos(PI*rise))-.00028*v
                                      +.24*max(0.,-d->qpos[5])*(1.-rise));
            o[47]=max(o[47],d->qpos[5]);
        }
        if(resetting){
            double from=liftAt;
            if(t>=from){
                // The pad floats up, returns over the waiting train, then relaxes to home.
                double height=.45*.5*(1-cos(PI*clamp((t-from)/.05,0.,1.)));
                height-=.45*.5*(1-cos(PI*clamp((t-1.078)/.030,0.,1.)));
                d->qfrc_applied[5]=1e6*(clamp(.16*(height-d->qpos[5]),-.10,.10)-.001*d->qvel[5]);
            }
        }
        if(roll){
            // Yield in Z and spin about the track axis with a limited drive torque.
            double z=d->qpos[14],v=d->qvel[14];
            d->qfrc_applied[14]=1e6*(-.005-.006*z-.00018*v);
            double target=p[14];
            if(settling)target=0.;
            else if(mode==1)target*=cos(2*PI*3.*(runTime+p[30]));
            else if(mode==2&&time<reverseUntil)target*=-1.;
            else if(mode==3)target*=-1.;
            else if(mode==4)target=0.;
            if(brakeRoller)target*=ratio;
            if(stopped&&stopwheel)target=0.;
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

            d->qfrc_applied[15]=1e6*clamp(.00032*(target-d->qvel[15]),-.018,.018);
            if(kind){
                d->qfrc_applied[14]=1.e6*(.005-.040*z-.00024*v);
                d->qfrc_applied[15]=1.e6*(spin-.000007*d->qvel[15]);
            }
            if(dyn){
                dyn[0]=min(dyn[0],z);dyn[1]=max(dyn[1],z);
                dyn[2]=max(dyn[2],abs(d->qvel[15]));
                dyn[3]=max(dyn[3],abs(spin));
                dyn[4]+=dt*spin*d->qvel[15]*.001;
            }
            o[45]=max(o[45],z);
            o[46]=min(o[46],z);
        }
        if(d->qpos[5]<bottom){
            o[27]=max(o[27],bottom-d->qpos[5]);
            d->qpos[5]=bottom;
            if(d->qvel[5]<0)d->qvel[5]=0;
        }
        // Finite-mass plunger, spring drive, viscous damping, and mechanical end stops.
        const double travel=H-.10;
        auto& z=d->qpos[6]; auto& v=d->qvel[6];
        if(z< -travel||z>0){
            o[44]=max(o[44],abs(z-clamp(z,-travel,0.)));
            if((z< -travel&&v<0)||(z>0&&v>0))v=0;
            z=clamp(z,-travel,0.);
        }
        if(k0>=0&&k%every==poll){
            // Two ms sample delivery delay. A closed indication must follow a prior open indication.
            double measured=z+travel+p[16]+.015*sin(2*PI*83*time);
            if(optics){
                int tick=k/every;
                bladeRing[tick%4]=measured+datum(15,0)+.009*state(15,tick,0);
                measured=bladeRing[(tick+4-int(datum(15,4)))%4];
            }
            bool closed=(p[17]==1)||(p[17]!=2&&measured<.105);
            if(t<.235&&!closed)open++;
            if(resetting&&t>=1.139999){
                idleClosed=closed?idleClosed+1:0;
                idleOpen=closed?0:idleOpen+1;
            }
            if(t>.3459&&t<.3541)closure=closed?closure+1:0;
        }
        if(!block&&t>=abortAt-1.e-9&&t<.36){
            block=true; o[52]=t;flags|=64; o[39]=flags;
        }
        if(abs(t-.357)<dt/2){
            o[40]=z+travel; o[41]=closure;
            if(!block&&(open<5||closure<5)){block=true;o[37]=1;}
        }
        double desired=block?0.:-travel*.5*(1-cos(PI*clamp((t-.240)/.085,0.,1.)));
        if(resetting){
            double from=openAt;
            desired=-travel*.5*(1+cos(PI*clamp((t-from)/.085,0.,1.)));
        }
        // On a later request, lift the blade from its measured resting position.
        if(hold&&prior&&time<.085)desired=-travel*.5*(1+cos(PI*clamp(time/.085,0.,1.)));
        if(raiseBy>0&&prior&&time<.15&&t<press){
            double f=.5*(1-cos(PI*clamp((time-.005)/.035,0.,1.)));
            f*=.5*(1+cos(PI*clamp((time-.10)/.040,0.,1.)));
            d->qfrc_applied[5]+=1e6*(f*clamp(.12*(raiseBy-d->qpos[5]),-.08,.08));
        }
        double drive=clamp(.16*(desired-z),-p[18],p[18]);
        o[42]=max(o[42],abs(drive));
        d->qfrc_applied[6]=1.e6*(drive-.00085*v);
        if(t>=.36&&!block)approved=true;
        if(approved)o[43]=1;
        move(3,.360,span16,block?0.:L+1.05);
        if(!resetting)floor16[0]=max(floor16[0],abs(d->qvel[7]));
        move(4,.360,.090,0);
        move(5,.360,.040,block?0.:(sideways?strokeGate:.60)); move(6,.360,.040,(block||sideways)?0.:.80);
        move(7,.360,.040,block?0.:(sideways?strokeGate:.60)); move(8,.360,.040,(block||sideways)?0.:.80);
        move(9,.360,.040,block?0.:.80);
        // A one-way absorbing collector, beyond the measured outlet. Never discard uncounted pieces.
        for(int j=0;j<n;j++)if((sunk>>j)&1){
            double* a=d->qpos+offset+7*j;
            a[0]=65+35*j;a[1]=-200.;a[2]=25.;a[3]=1.;a[4]=a[5]=a[6]=0.;
            mju_zero(d->qvel+offset+6*j,6);
        }
        if(p[24]>0&&abs(time-p[24])<dt*.5)
            for(int j=0;j<n;j++) o[57]=max(o[57],mju_norm3(d->qvel+offset+6*j));
        if(dyn){
            dyn[5]=max(dyn[5],d->qpos[9]);
            dyn[6]=max(dyn[6],d->qpos[11]);
            dyn[7]=max(dyn[7],d->qpos[13]);
        }
        if(action&&k==change&&k0<0){
            for(int g=0;g<ng;g++){
                int w=label[g];bool wall=1<=w&&w<=4;
                if((action==1&&w==6)||(action==2&&w==7)||(action==3&&(w==1||w==3))||(action==4&&(w==2||w==4)))
                    m->geom_contype[g]=m->geom_conaffinity[g]=0;
                if((action==5&&w==5)||(action==6&&wall)||(action==7&&(wall||w==5)))m->geom_friction[3*g]=.05;
            }
        }
        mj_step(m,d);
        if(record13 && k%every==0 && k/every<4300){
            double *w=record13+7*m->nbody*(k/every);
            for(int j=0;j<m->nbody;j++){
                copy_n(d->xpos+3*j,3,w+7*j);
                copy_n(d->xquat+4*j,4,w+7*j+3);
            }
        }

        if(k0<0&&k>tmax-lround(.120/dt)){
            bool touch[24][10]={};double net[24]={};
            for(int ci=0;ci<d->ncon;ci++){
                auto &c=d->contact[ci];
                if(c.efc_address<0)continue;
                double f[6];mj_contactForce(m,d,ci,f);
                for(int e=0;e<2;e++){
                    int j=c.geom[e]-ng;if(j<0)continue;
                    int g=c.geom[1-e],w=label[g];double sign=e?1.:-1.;
                    double axis=0;
                    for(int v=0;v<3;v++)axis+=sign*f[v]*(C*c.frame[3*v+1]-S*c.frame[3*v+2]);
                    if(f[0]>1.)touch[j][w]=true;
                    late[j][10+w]+=axis*1.e-6*dt;
                    late[j][20+w]+=f[0]*1.e-6*dt;
                    net[j]+=axis;
                }
            }
            for(int j=0;j<n;j++){
                for(int w=0;w<10;w++)if(touch[j][w])late[j][w]+=dt;
                if((touch[j][1]||touch[j][3])&&(touch[j][2]||touch[j][4]))late[j][30]+=dt;
                auto id=offset+6*j;
                double reported=(C*d->qfrc_constraint[id+1]-S*d->qfrc_constraint[id+2]);
                late[j][31]=max(late[j][31],abs(reported-net[j])*1.e-6);
                late[j][32]+=dt;
                late[j][33]+=dt*d->qpos[14];
                late[j][34]+=dt*d->qpos[5];
                late[j][35]+=dt*d->qvel[15];
            }
        }
        o[0]=time;
        if(abs(d->time-initialTime-time-dt)>1e-6)return -1;
        for(int j=0;j<mjNWARNING;j++)if(d->warning[j].number>0)return -2;
        for(int j=0;j<n;j++){
            auto v=d->qvel+offset+6*j;
            double speed=mju_norm3(v);
            o[6]=max(o[6],speed);
            
            if(!isfinite(speed)||speed>4000)return -3;
        }
        // Contacts and xmat represent time k, before integration of the step.
        double normals[24][64][3],blade=0.,shoe=0.,pad[24]={};
        int count[24]={};bool pin[24]={};bool region[24][3]={};
        int opp[24][64],first[24]={},second[24]={};
        double forces[24][64],pairload[24]={};
        obs[12]++;
        if(d->nisland>0){
            int it=0;
            for(int j=0;j<min(d->nisland,int(mjNISLAND));j++)it=max(it,d->solver_niter[j]);
            obs[13]+=it>=m->opt.iterations;
            obs[14]=max(obs[14],double(it));
        }
        if(obs[18]<0)for(int j=0;j<n;j++){
            auto center=d->xpos+3*(m->nbody-n+j);
            if(!((sunk>>j)&1)&&center[1]<-12.675&&center[2]<12.){
                obs[18]=time;obs[19]=center[0];obs[20]=center[1];obs[21]=j;
            }
        }
        for(int i=0;i<d->ncon;i++){
            auto& c=d->contact[i];
            if(k==0)o[1]=max(o[1],-c.dist);
            if(c.efc_address<0)continue;
            double load=d->efc_force[c.efc_address]*1e-6;
            for(int e=0;e<2;e++){
                int j=c.geom[e]-ng,g=c.geom[1-e];
                if(j<0)continue;
                int zone=group[g];
                if(!settling && t>=.36 && !resetting && approved){
                    if(m->geom_bodyid[g]==m->jnt_bodyid[7]){
                        floor16[1]=max(floor16[1],load);
                        floor16[2]+=dt*load;
                    }
                    floor16[3]=max(floor16[3],load);
                    floor16[4]=max(floor16[4],-c.dist);
                }
                int stage=settling?0:(k0<0?1:(t<.36?2:(resetting?4:3)));
                logs[5+stage]=max(logs[5+stage],-c.dist);
                if(-c.dist>.25 && logs[0]<0){
                    logs[0]=time;logs[1]=stage;logs[2]=zone;logs[3]=j;logs[4]=g;
                }
                if(-c.dist>logs[11]){
                    logs[10]=time;logs[11]=-c.dist;logs[12]=stage;logs[13]=zone;logs[14]=j;logs[15]=g;
                    copy_n(c.pos,3,logs+16);logs[19]=load;
                }
                if(settling)logs[20]=max(logs[20],load);else logs[21]=max(logs[21],load);
                if(settling)o[55]=max(o[55],-c.dist);else o[56]=max(o[56],-c.dist);
                if(settling&&time>=p[24]-.05)o[58]=max(o[58],-c.dist);
                if((zone==14||zone==4)&&load>1.e-6&&o[60]<0)o[60]=time;
                if(-c.dist>o[4]){
                    o[4]=-c.dist;o[7]=zone;o[8]=time;o[9]=j;
                }
                if(zone>=4&&zone<11)o[28]=max(o[28],-c.dist);
                if(load>1.e-6)mask[j]|=1<<zone;
                if(load>diag[20]){diag[20]=load;diag[21]=time;diag[22]=zone;}
                if(zone==1 && load>diag[23]){diag[23]=load;diag[24]=time;diag[25]=g;}
                if(zone==6)blade+=load;
                if(zone==14)o[48]=max(o[48],load);
                if(zone==5){shoe+=load;pad[j]+=load;}
                if(load>1.e-6){
                    if(zone==1&&obs[2]<0)obs[2]=time;
                    if((g==fingerA||g==fingerB)&&obs[3]<0)obs[3]=time;
                    if(zone==4&&obs[4]<0)obs[4]=time;
                    if(zone==14&&obs[5]<0)obs[5]=time;
                    if(!settling && zone==2 && obs[16]<0)obs[16]=time;
                    if(zone==1 && c.pos[1]>-35 && obs[23]<0)obs[23]=time;
                }
                if(load<.5)continue;
                double a[3];mju_scl3(a,c.frame,e?1.:-1.);
                for(int r=0;r<count[j];r++)if(mju_dot3(a,normals[j][r])<-.5){
                    pin[j]=true;
                    int z1=group[g],z2=group[opp[j][r]];
                    if((z1==1&&z2==12)||(z1==12&&z2==1))region[j][0]=true;
                    if((z1==1&&(z2==2||z2==16))||(z2==1&&(z1==2||z1==16)))region[j][1]=true;
                    if(z1==4||z2==4||z1==5||z2==5||z1==6||z2==6||z1==8||z2==8||z1==14||z2==14)region[j][2]=true;
                    if(min(load,forces[j][r])>pairload[j]){
                        first[j]=opp[j][r];second[j]=g;
                        pairload[j]=min(load,forces[j][r]);
                    }
                }
                if(count[j]<64){opp[j][count[j]]=g;forces[j][count[j]]=load;}
                if(count[j]<64)mju_copy3(normals[j][count[j]++],a);
            }
        }
        for(int j=0;j<n;j++){
            dwell[j]=pin[j]?dwell[j]+1:0;
            for(int z=0;z<3;z++){
                times[j][z]=region[j][z]?times[j][z]+1:0;
                obs[24+z]=max(obs[24+z],times[j][z]*dt);
            }
            // Slots have horizontal play, and the rail cannot approach the underside or back of a finger.
            obs[27]=max(obs[27],max(d->qpos[1],d->qpos[3]));
            obs[28]=max(obs[28],max(d->qpos[0],d->qpos[2]));
            if(dwell[j]*dt>o[5]){o[5]=dwell[j]*dt;o[30]=j;o[31]=time;
                obs[0]=first[j];obs[1]=second[j];obs[6]=pairload[j];obs[7]=dwell[j]*dt;
                auto v=d->xpos+3*(m->nbody-n+j);copy_n(v,3,obs+8);obs[11]=time;obs[15]=j;obs[17]=t;}
        }
        o[10]=max(o[10],blade);o[11]=max(o[11],shoe);
        if(blade>1e-6&&o[49]<0)o[49]=t;
        if(k0<0&&prior){
          prof[6]=max(prof[6],blade);prof[7]=max(prof[7],shoe);
          if(time<=.10)prof[8]=max(prof[8],shoe);
        }
        if(resetting){
          if(blade>1.e-6&&prof[2]<0)prof[2]=t;
          prof[9]=max(prof[9],blade);
          if(t>1.14)prof[10]=max(prof[10],blade);
          prof[11]=max(prof[11],shoe);
          if(t>1.14)prof[12]=max(prof[12],shoe);
        }
        if(t>=.0&&t<.22)prof[13]=max(prof[13],shoe);
        if(t<=.3600001)o[29]=max(o[29],blade);
        if(resetting){
            o[71]=max(o[71],blade);o[72]=max(o[72],shoe);
            for(int j=0;j<n;j++)if(pin[j])o[75]=1;
        }
        if((!prior&&o[1]>1.e-5)||o[4]>.75)return -4;
        if(k%every==0||k%every==poll||k0>=0){
            for(int j=0;j<n;j++)pieces[j].project(m,d,ng+j,D);
            if((resetting||k0<0)&&k%every==poll){
            int overlap=0;
            for(int j=0;j<n;j++)if(!((sunk>>j)&1)){
                auto &item=pieces[j];
                if(resetting){
                    if(prof[0]<0&&item.beam(m,L-2.,.50*h,W))prof[0]=t;
                    if(prof[1]<0&&item.b.hi.y>0.)prof[1]=t;
                    if(item.b.hi.y>0.)overlap++;
                    if(t>=1.148){
                        prof[5]=max(prof[5],item.b.hi.y);
                        prof[15]=max(prof[15],double(overlap));
                    }
                }
            }
            }
            if(!settling&&k0<0&&k%every==poll){
                if(mode==2&&!settling){
                    bool dark=false;
                    // Light across the channel upstream of the roller, below its resting surface.
                    for(const auto& b:pieces)
                        if(b.beam(m,p[27],.42*h,W+3.2)){dark=true;break;}
                    darkRun=dark?darkRun+1:0;
                    if(darkRun>=115&&time>=reverseUntil+.110){
                        reverseUntil=time+.105;darkRun=0;o[59]++;
                        if(o[62]<0)o[62]=time;
                    }
                }
                int delayed=-1;
                if(optics){
                    int tick=k/every,which=-1;
                    for(int j=0;j<n;j++)if(pieces[j].beam(m,L-2.+datum(0,0),.50*h+datum(0,1),W)){which=j;break;}
                    if(which>=0 && !test(0,tick,attenuation))which=-1;
                    triggerRing[tick%5]=which;
                    delayed=triggerRing[(tick+5-int(datum(0,4)))%5];
                }
                for(int j=0;j<n;j++)if(optics?j==delayed:pieces[j].beam(m,L-2.,.50*h,W)){
                    k0=k;hit=j;o[2]=time;o[3]=j;t=0.;
                    for(int b=0;b<n;b++)if(b!=j&&!((sunk>>b)&1)){
                        prof[16]=max(prof[16],pieces[b].b.hi.y);
                        if(pieces[b].b.hi.y>0.)prof[17]++;
                    }
                    for(int b=0;b<n;b++)if(b!=j&&!((sunk>>b)&1)&&pieces[b].b.hi.y>best){
                        best=pieces[b].b.hi.y;firstOther=b;
                    }
                    prof[23]=firstOther+1;prof[18]=z+travel;break;
                }
            }
            if(k%every==0){
                int frame=k/every;
                if(frame>=max_frames)return -7;
                o[12]=frame+1;
                for(int j=0;j<n;j++){
                    const auto&p=pieces[j];auto b=p.b;
                    auto r=tr+(frame*n+j)*18;
                    auto center=d->xpos+3*(m->nbody-n+j);
                    auto quat=d->xquat+4*(m->nbody-n+j);
                    r[0]=time;r[1]=p.seam;r[2]=b.lo.x;r[3]=b.hi.x;
                    r[4]=b.lo.y;r[5]=b.hi.y;r[6]=b.lo.z;r[7]=b.hi.z;
                    r[8]=mask[j];mask[j]=0;
                    copy_n(center,3,r+9);copy_n(quat,4,r+12);
                    r[16]=blade;r[17]=shoe;
                    if(!settling&&p.seam>=0)beyond[j]=true;
                    if(!((sunk>>j)&1)&&(center[1]<-74.0||center[2]>265.0||
                       (center[1]<-12.675&&(abs(center[0])>16.2||center[2]<10.0))))
                        o[61]=double(int(o[61])|(1<<j));
                    if(b.hi.y>=-D&&b.hi.z< -5&&t<.360)o[34]=1;
                    if(b.lo.y<-D&&p.seam<-2&&center[2]<10)o[38]=1;
                }
            }
            if(k0>=0){
                auto b=pieces[hit].b;
                if(sense&&k%every==poll&&t>=.2259999&&
                   (t<.2309999||(delay>=0&&!block&&t<.36&&o[51]<0))){
                    auto dark=[&](double y,double z){
                        int id=y==-2. ? 1+int(lround((z/h-.2)/.3)) :
                           y==-.40 ? 4+int(lround((z/h-.2)/.3)):
                           y==.42*L ? 7 : (y==.75*L ? (z>h ? 8:9) : (y==.62*L?10:11));
                        y+=datum(id,0);z+=datum(id,1);
                        // Thirteen point area approximation of a masked 0.5 mm optical aperture.
                        int covered=0;
                        for(int a=-2;a<=2;a++)for(int c=-2;c<=2;c++){
                           if(a*a+c*c>4)continue;
                           for(const auto& piece:pieces)if(piece.beam(m,y+phase_y+a*.112,z+phase_z+c*.112,W)){
                               covered++;break;
                           }
                        }
                        return test(id,int(lround(1000*t)),covered*attenuation/13.);
                    };
                    if(t>.2309999){
                        // Continue observing the unoccupied station beyond the initial window.
                        // Skip the simulated obscuration interval to exercise an electronics fault.
                        if(t<p[22]||t>=p[23]){
                            for(double frac:{.20,.50,.80})if(dark(-2.,h*frac)){
                                o[51]=t;abortAt=t+delay;break;
                            }
                        }
                    }else{
                    samples++;
                    for(double frac:{.20,.50,.80})if(dark(-2.,h*frac))flags|=1;
                    if(!dark(.42*L,.50*h)||!dark(.75*L,.50*h))flags|=2;
                    if(!dark(.62*L,.80*h))flags|=128;
                    if(H-h>1.15&&dark(.75*L,h+.65))flags|=4;
                    if(p[19]&&dark(L-.70,.85))flags|=16;
                    if(p[20])for(double height:{.20*h,.50*h,.80*h})
                        if(dark(-.40,height))flags|=32;
                    }
                }
                if(sense&&abs(t-.236)<dt/2){
                    if(samples!=5)flags|=8;
                    block=flags!=0;
                    o[39]=flags;
                }
                bool seat=b.lo.x>=-W/2-.03&&b.hi.x<=W/2+.03&&b.lo.y>=.02&&b.hi.y<=L+.03&&b.lo.z>=-.03&&b.hi.z<=H+.03;
                if(t>=.2199999&&t<=.3600001){
                    for(int u=0;u<m->mesh_vertnum[pieces[hit].mesh];u++){
                        const auto& v=pieces[hit].v[u];
                        if(v.y>=.15&&v.y<=L-.05&&v.z>=.15&&v.z<=H-.15)
                            o[50]=max(o[50],abs(v.x)*cosine+v.y*sine-bound);
                    }
                }
                if(seat&&!had_seat){o[18]=time;had_seat=true;}
                if(t>=.2199999&&t<=.3600001&&!seat)o[13]=1;
                if(t>=.2199999&&t<=.3600001&&b.lo.y<0)o[15]=1;
                for(int j=0;j<n;j++){
                    auto z=pieces[j].b;
                    if(j!=hit){
                        if(t>=.2199999&&t<=.3600001){
                            if(z.hi.y>-.65)o[14]=1;
                            if(z.hi.y>-.60)o[15]=1;
                            o[25]=max(o[25],z.hi.y);
                        }
                        if(t>.3600001&&t<.8099999&&(z.hi.y>-.57||(z.lo.z<-.03&&z.lo.y>-D+1.5*L)))o[16]=1;
                    }
                    if(t>.3600001&&began[j]&&lastTop[j]>=-5&&z.hi.z< -5){
                    if(floor16[5]==0.){floor16[5]=t;floor16[6]=mju_norm3(d->qvel+offset+6*j);}
                        const double ymid=.5*(z.lo.y+z.hi.y),xmid=.5*(z.lo.x+z.hi.x);
                        if(ymid>=-1. && ymid<=L+4. && abs(xmid)<=W/2+3.)
                            o[53]=double(int(o[53])|(1<<j));
                        else{
                            o[54]=double(int(o[54])|(1<<j));
        if(used>=1024)return -14;
        const auto pos=d->xpos+3*(m->nbody-n+j);
        double *rec=reports[used++];
        rec[0]=time;rec[1]=j;rec[2]=pieces[j].seam;rec[3]=z.hi.y;
        rec[4]=pos[0];rec[5]=pos[1];rec[6]=pos[2];rec[7]=beyond[j];
        rec[8]=z.lo.x;rec[9]=z.hi.x;rec[10]=z.hi.z;
    
                            if(beyond[j]||pieces[j].seam>=-2.0||z.hi.y>-D+1.5*L)
                                o[63]=double(int(o[63])|(1<<j));
                        }
                    }
                    lastTop[j]=z.hi.z;began[j]=true;
                    if(t>.3600001&&z.hi.z< -5&&z.hi.y>=-.57){
                        o[17]=double(int(o[17])|(1<<j));
                        if(j==hit&&o[33]<0)o[33]=time;
                    }
                }
                // Two 0.5 mm aperture beams across the receiving chute. Count a dark run once,
                // rearm after 4 ms of clear light. Sensor input combines all pieces, without IDs.
                if(k%every==poll&&t>=.36&&t<.659999){
                    bool obscured=false;
                    const int index=int(lround(1000*t))-360;
                    if(index<0||index>=300||pairid<0||pairid>=6)return -18;
                    for(int pair=0;pair<6;pair++){
                      if(pair!=pairid&&!scanlog)continue;
                      for(int sensor=0;sensor<2;sensor++){
                        int id=12+sensor,cover=0;
                        double f=lenses[pair][sensor];
                        for(int a=-2;a<=2;a++)for(int c=-2;c<=2;c++){
                            if(a*a+c*c>4)continue;
                            for(const auto& item:pieces)
                                if(item.beam(m,f*L+phase_y+datum(id,0)+.112*a,-5.+phase_z+datum(id,1)+.112*c,W+6.)){
                                    cover++;break;
                                }
                        }
                        if(scanlog)scanlog[12*index+2*pair+sensor]=cover;
                        if(pair!=pairid)continue;
                        bool shadow=test(id,int(lround(1000*t)),cover*attenuation/13.);
                        if(optics){
                            pulseRing[sensor]=((pulseRing[sensor]<<1)|int(shadow))&31;
                            shadow=(pulseRing[sensor]>>int(datum(id,4)))&1;
                            optStats[sensor+1]+=shadow;
                        }
                        if(shadow)obscured=true;
                      }
                    }
                    if(obscured){
                        clearLength=0;darkLength++;o[67]++;
                        if(darkLength>=2&&!activeBand){
                            pulses++;activeBand=true;
                            if(o[69]<0)o[69]=time;
                        }
                    }else{
                        darkLength=0;clearLength++;
                        if(clearLength>=4)activeBand=false;
                    }
                    o[65]=pulses;o[66]=clearLength;
                }
                if(abs(t-.240)<dt/2){
                    o[19]=b.lo.y;o[20]=b.hi.y;o[21]=b.lo.z;o[22]=b.hi.z;
                    o[23]=max(-b.lo.x,b.hi.x)-W/2;
                    o[26]=shoe-pad[hit];o[32]=pad[hit];
                }
                if(t>=.220&&t<=.360&&shoe-pad[hit]<1.e-6)o[24]+=dt;
                if(t>=0&&t<=.36){
                    for(int j=0;j<n;j++)if(j!=hit&&!((sunk>>j)&1)){
                        if(pad[j]>1.e-6&&prof[14]<0)prof[14]=t;
                        if(pieces[j].b.hi.y>-.65)prof[19]+=dt;
                    }
                    if(firstOther>=0){
                    prof[24]=max(prof[24],pad[firstOther]);
                    if(pad[firstOther]>1.e-6)prof[25]+=dt;
                    double third=shoe-pad[hit]-pad[firstOther];
                    if(third>1.e-6)prof[26]+=dt;
                    if(t>=.22&&third>1.e-6&&pad[firstOther]<1.e-6)prof[27]+=dt;
                    if(abs(t-.240)<dt/2){
                        prof[28]=pad[firstOther];prof[29]=third;prof[30]=pieces[firstOther].b.hi.y;
                        for(int j=0;j<n;j++)if(j!=hit&&!((sunk>>j)&1)){
                            if(pieces[j].b.hi.y>pieces[firstOther].b.hi.y+.001)prof[31]=1;
                            if(pieces[j].b.hi.y>-.65)prof[32]++;
                        }
                    }
                    if(t>=.22&&pieces[firstOther].b.hi.y>-.65&&third>1.e-6&&pad[firstOther]<1.e-6)prof[33]+=dt;
                    if(t<=.22)prof[34]=max(prof[34],best-pieces[firstOther].b.hi.y);
                }
                if(abs(t-.240)<dt/2){
                    for(int j=0;j<min(5,n);j++)prof[35+j]=pad[j];
                }
                prof[20]=max(prof[20],pad[hit]);
                    prof[21]=max(prof[21],shoe-pad[hit]);
                }
            }
        }
        if(k0<0){
            if(k>=tmax)return 0;
        }else{
            if(abs(t-.360)<dt/2){
                o[35]=o[4];o[36]=o[5];
                // Scoring only. No simulated contact metrics feed the controller.
            }
            if(!resetting&&t>=.6599999){
                if(!approved||pulses!=1||clearLength<8)return 0;
                resetting=true;o[68]=1;o[70]=time;
                for(int j=0;j<n;j++)if((int(o[53])>>j)&1){
                    if(pieces[j].b.hi.z< -12.){
                        sunk|=1<<j;o[64]=sunk;
                        m->geom_contype[ng+j]=0;m->geom_conaffinity[ng+j]=0;
                    }
                }
            }
            if(resetting&&t>=1.1499999){
                prof[3]=idleClosed;prof[4]=idleOpen;prof[22]=d->qpos[6]+travel;
                o[73]=abs(d->qpos[6]+(hold?travel:0.));o[74]=abs(d->qpos[5]);
                o[76]=int(o[73]<.10&&o[74]<.15&&(!hold||idleClosed>=5));
                return 0;
            }
        }
    }
}

extern "C" int get_covers(){return covered;}
extern "C" int test_beam(mjModel*m,mjData*d,int g,double D,double y,double z,double width){
Body b; b.project(m,d,g,D);int prev=covered;
return b.beam(m,y,z,width)?(covered>prev?2:1):0;
}
