// Time integration for the stage fixtures. Drive coordinates are restored each substep.
#include <mujoco/mujoco.h>
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
constexpr double PI = 3.14159265358979323846;
extern "C" int simulate(const mjModel*m,mjData*d,int n,int steps,int stride,int mode,double hz,int phase,double beta,double radius,double lift,double start,double duration,double *record,double *stats,const double *cfg,const double *err,double *events,double *report){
    // The legacy arm bypasses all scheduling changes. Only simulated sensor readings trigger decisions.
    const bool live=cfg[0],trigger=cfg[1],early=cfg[2],preload=cfg[3];
    const int tries=cfg[4],latency=cfg[7];
    const double wiggle=cfg[5]*PI/180,coast=cfg[6],cutoff=cfg[10];
    const double dt=m->opt.timestep;
    const int tick=lround(.01/dt);
    int due=160,seen=-1,attempt=0,turn=-1,done=-1,firstcheck=-1;
    double retry=-100,brake=100,gap=10.1;
    const double ray[3]={cfg[8],-15.1,22.65+cfg[9]},along[3]={0,1,0};
    auto step01=[](double h){return .5-.5*cos(PI*clamp(h,0.,1.));};
    int links[12];
    for (int p=0;p<n;p++) links[p]=m->body_geomadr[m->nbody-n+p];
    int ids[12]; const char* names[]={"hl","hr","rot","brush","ly","lz","ry","rz","drum","gate","gl","gr"};
    for(int i=0;i<12;i++) ids[i]=mj_name2id(m,mjOBJ_JOINT,names[i]);
    auto setPosition=[&](int i,double x,double v){int j=ids[i];if(j>=0){d->qpos[m->jnt_qposadr[j]]=x;d->qvel[m->jnt_dofadr[j]]=v;}};
    double measured[512]={};
    bool cut=false,permit=false;
    int lead=lround(cfg[36]*.001/dt);
    int frame=0, nq=m->nq, fail=0;
    double maxPen=0, maxV=0, first=-1, worstTime=0, worstB=0, initial=0, worstA=0;
    vector<int> dwell(n),crossed(n);
    vector<vector<const double*>> normals(n);

    // The physical drive has one phase shared by both stairs.
    const double nominal=2*PI*hz, limit=cfg[12]*1e6, reflected=cfg[13], rail=cfg[14];
    const int samples=cfg[15], pulse=cfg[16];
    const double delay_stop=cfg[17];
    double theta=0,omega=nominal,slow=0;
    const int landing=int(cfg[19]); // 0 archived, 1 closed landing, 2 open with new beam, 3 require passage as well
    const bool deck=landing==1||landing==3;
    const bool high=deck||landing==2;
    const int rest=int(cfg[20]), openTicks=int(cfg[21]), holdTicks=int(cfg[22]);
    const double delay=cfg[23], height=cfg[24];

    const int stop=mj_name2id(m,mjOBJ_JOINT,"stop");
    bool blocked=false;
    double lowest=9.65;
    int closedTicks=0;
    int lowerSeen=-1, drop=-1, pending=-1;
    if(high)due=180;
    for(int k=0;k<=steps;++k){
        double t=m->opt.timestep*k, w=2*PI*hz, a=w*t, q=sin(a),z=cos(a);
        double b=beta*PI/180;
        double elapsed=t-.34;
        bool on=elapsed>=0 && elapsed<duration;
        double u=on?min({1.,elapsed/.055,(duration-elapsed)/.055}):0;
        double du=on?(elapsed<.055?1/.055:elapsed>duration-.055?-1/.055:0):0;
        double amp=1.5*u*q, speed=1.5*(u*w*z+du*q);
        if(mode==3||mode==4) {setPosition(0,amp,speed);setPosition(1,(mode==3?1:-1)*amp,(mode==3?1:-1)*speed);}
        if(mode==5||mode==6){
            double speed=2*PI*1.6;
            setPosition(2,speed*clamp(elapsed,0.,duration),on?speed:0.);
        }
        if(stop>=0){
            int idx=m->jnt_qposadr[stop],dof=m->jnt_dofadr[stop];
            if(k==0)d->qpos[idx]=9.65;
            double &pos=d->qpos[idx],&speed=d->qvel[dof];
            if((pos<=0 && speed<0)||(pos>=9.65 && speed>0))speed=0;
            pos=clamp(pos,0.,9.65);
            double vel=seen<0?-1.:(t-.01*seen-cfg[27])/.095;
            double target=9.65*(1.-step01(vel));
            double force=clamp(22000*(target-pos)-330*speed,-cfg[28]*1e6,cfg[28]*1e6);
            d->qfrc_applied[dof]=force;
            report[66]=max(report[66],fabs(force)*1e-6);
            if(seen>=0)lowest=min(lowest,pos);
            report[67]=lowest;
            report[68]=pos;
            if(k%tick==0 && k>0){
                double sensed=pos+err[4*512+512+k/tick];
                closedTicks=(sensed<.32)?closedTicks+1:0;
                if(drop>=0 && k/tick==drop){
                    report[69]=pos;
                    if(cfg[29] && closedTicks<3){
                        blocked=true;
                        report[70]=1;
                        due=drop;
                        drop=-1;
                    }
                }
                if(cfg[29] && pos>.50 && turn>=0) report[71]=1;
            }
        }
        if((k+lead)%tick==0 && k>0){
            int h=(k+lead)/tick;
            const double* noise=err+4*h;
            bool hit=false;
            for(int p=0;p<n;p++){
                double range=mj_rayMesh(m,d,links[p],ray,along,nullptr);
                if(range>=0 && range<30.2)hit=true;
            }
            double gl=d->qpos[m->jnt_qposadr[ids[10]]],gr=d->qpos[m->jnt_qposadr[ids[11]]];
            if(cfg[11]>0)for(int side:{-1,1}){
                const double off[3]={3.50*side+cfg[8],-15.1,22.35+cfg[9]};
                for(int p=0;p<n;p++){
                    double range=mj_rayMesh(m,d,links[p],off,along,nullptr);
                    if(range>=0 && range<30.2)hit=true;
                }
            }
            // Independent path from the same sensors, not independent observations.
            bool blockedByBeam=noise[2]>0?true:(noise[2]<0?false:hit);
            bool shut=gl+noise[0]>cutoff && gr+noise[1]>cutoff;
            bool switchOn=noise[3]>0?true:(noise[3]<0?false:shut);
            permit=switchOn&&!blockedByBeam;
        }
        if(k%tick==0 && k>0){
            int h=k/tick;
            double *row=events+10*h;
            const double *noise=err+4*h;
            // Geometry transforms are from the previous substep. Port is represented by a clear path.
            bool hit=false;
            for(int p=0;p<n;p++){
                double range=mj_rayMesh(m,d,links[p],ray,along,nullptr);
                if(range>=0 && range<30.2)hit=true;
            }
            double gl=d->qpos[m->jnt_qposadr[ids[10]]],gr=d->qpos[m->jnt_qposadr[ids[11]]];
            if(cfg[11]>0)for(int side:{-1,1}){
                const double off[3]={3.50*side+cfg[8],-15.1,22.35+cfg[9]};
                for(int p=0;p<n;p++){
                    double range=mj_rayMesh(m,d,links[p],off,along,nullptr);
                    if(range>=0 && range<30.2)hit=true;
                }
            }
            gap=10.1-gl-gr;
            row[0]=hit; row[1]=gap;
            row[2]=noise[2]>0?1:(noise[2]<0?0:hit);
            row[3]=(gl+noise[0]>cutoff && gr+noise[1]>cutoff);
            row[4]=noise[3]>0?1:(noise[3]<0?0:row[3]);
            int j=max(0,h-latency);
            // The extra channel looks across the full mouth via a reserved hole above the supports.
            double *upper=report+96;
            if(high){
                const double at[3]={-12.0,delay+cfg[25],height+cfg[26]},across[3]={1,0,0};
                bool flag=false;
                for(int p=0;p<n;p++){
                    double z=mj_rayMesh(m,d,links[p],at,across,nullptr);
                    flag|=z>=0 && z<24.;
                }
                upper[h]=err[4*512+h]>0?1:(err[4*512+h]<0?0:flag);
                if(cfg[30]){
                    const double last[3]={-12., -4.45+cfg[31],height+cfg[32]};
                    bool end=false;
                    for(int p=0;p<n;p++){
                        double z=mj_rayMesh(m,d,links[p],last,across,nullptr);
                        end|=z>=0 && z<24.;
                    }
                    flag|=end;
                    upper[h]=upper[h]||(err[3072+h]>0?true:(err[3072+h]<0?false:end));
                }
                report[608+h]=flag;
            }
            bool detect=j>=max(2,samples);
            for(int q=0;detect && q<samples;q++)detect=events[10*(j-q)+2];
            if(detect && lowerSeen<0){lowerSeen=h;report[63]=h;}
            if(high){
                detect=j>=3;
                for(int q=0;detect && q<3;q++)detect=upper[j-q];
            }
            if(seen<0 && detect && (!high||h<180)){
                seen=h;
                if(live && trigger && h<140)due=max(preload?104:(early?50:110),h+20);
                if(high){
                    drop=h+rest;
                    due=drop+openTicks+holdTicks+18;
                    report[61]=drop;
                }
                if(live && coast>0)brake=t+delay_stop;
            }
            if(h==(pending>=0?pending:due) && turn<0){
                bool clear=true;
                for(int u=j-2;u<=j;u++)clear&=events[10*u+4] && !events[10*u+2];
                if(firstcheck<0)firstcheck=h;
                row[5]=1;
                if(stop>=0&&cfg[29]&&(blocked||closedTicks<3))clear=false;
                if(landing==3 && (lowerSeen<drop || lowerSeen<0))clear=false;
                if(clear && seen>=0 && (pending>=0 || cfg[33]==0) && !permit){
                    report[80]++;
                    clear=false;
                }
                if(!live || (clear && seen>=0)){
                    if(pending<0 && cfg[33]>0){
                        pending=h+int(cfg[33]);
                        report[74]++;
                    }else{
                    if(stop>=0)report[72]=report[68];
                    turn=h;done=turn+106;row[6]=1;
                    report[8]=hit;report[9]=gap;
                    }
                }else if(!blocked && attempt<tries && (!high||seen>=0)){
                    pending=-1;retry=t;attempt++;due=h+38;row[7]=1;
                }else{done=h+5;row[8]=1;}
            }
            row[9]=attempt;
            report[0]=due;report[1]=seen;report[2]=attempt;report[3]=turn;report[4]=firstcheck;
            report[5]=done;report[6]=h;report[7]=brake;
        }
        // Decelerate the orbital phase over coast seconds. No position jump.
        if(t>brake && coast>0){
            double tau=min(coast,t-brake),pct=tau/coast;
            a=w*(brake+.5*tau+coast*sin(PI*pct)/(2*PI));w*=1-step01(pct);
        }

        // With the forks reopening and the drive previously stopped, exercise one bounded pulse.
        if(limit && pulse && turn<0 && seen>=0 && retry>brake+coast){
            double p=(t-retry-.045)/.160;
            if(p>0 && p<1){
                double direction=pulse==1?1:(pulse==2?-1:(attempt==1?-1:1));
                w=direction*nominal*cfg[18]*pow(sin(PI*p),2);
                report[18]+=dt*abs(w)/(2*PI);
            }
        }
        const double command=w;
        if(limit){a=theta;w=omega;}
        // Either rail can move up and forward as the other returns below it.
        for(int j=0;j<=1;j++){
            double v=a+PI*(j==1 && phase==-1);
            setPosition(4+2*j,radius*sin(v),radius*w*cos(v));
            setPosition(5+2*j,lift*cos(v-b),-lift*w*sin(v-b));
        }
        if(ids[8]>=0){
            double tt=t-start;
            // Finite-torque motor. Open from -65 degrees and attempt one half turn.
            int j=ids[8], idx=m->jnt_qposadr[j], dof=m->jnt_dofadr[j];
            if(k==0) d->qpos[idx]=landing?0:-65*PI/180;
            double goal=tt<-.88?-65*PI/180:tt<0?0:PI;
            if(live){
                goal=(early?t<.02:tt<-.88)?-65*PI/180:0;
                if(landing)goal=0;
                if(turn>=0)goal=PI;
                else if(t-retry>=.07 && t-retry<.22){
                    double h=(t-retry-.07)/.15;
                    goal=(attempt%2?1:-1)*wiggle*step01(2*min(h,1-h));
                }
            }
            double speed=clamp(80*(goal-d->qpos[idx]),-4.2,4.2);
            // Test a shaft-angle watchdog. Wait one sample for the encoder.
            double torque=12000000.;
            if(turn>=0){
                torque=cfg[34]*1.e6;
                if(k%tick==0){
                    int h=k/tick;
                    measured[h]=round((d->qpos[idx]+err[3584+h])*(4096/(2*PI)))*(2*PI/4096);
                    int r=h-turn;
                    if(cfg[35] && r>=4 && r<=79 && !cut &&
                       measured[h-1]<175.*PI/180 && measured[h-1]-measured[h-4]<PI/180.){
                        cut=true;report[75]=h;report[76]=d->qpos[idx];
                    }
                }
            }
            d->qfrc_applied[dof]=cut?clamp(-500000.*d->qvel[dof],-torque,torque):clamp(5000000*(speed-d->qvel[dof]),-torque,torque);
        }
        if(ids[9]>=0 || ids[10]>=0){
            double tt=t-start;
            double frac=0,rate=0;
            if(tt>=-.16&&tt<=.32){
                if(tt<-.04){frac=(tt+.16)/.12;rate=1./.12;}
                else if(tt<=.20){frac=1;}
                else {frac=(.32-tt)/.12;rate=-1./.12;}
            }
            if(live){
                // A failed check fully reopens the forks, then recloses after 100 ms.
                if(preload && t<.82){
                    frac=t<.7?clamp((t-.02)/.12,0.,1.):(.82-t)/.12;
                }else if(t-retry<.12) frac=1-(t-retry)/.12;
                else if(due!=160 || attempt || t>=start)frac=clamp((t-(.01*due-.16))/.12,0.,1.);
                if(high){
                    if(drop<0)frac=deck?1.:0.;
                    else if(!attempt && t<.01*(drop+openTicks))
                        frac=deck?1.-clamp((100*t-drop)/openTicks,0.,1.):0.;
                    else if(t-retry<.12)frac=1-(t-retry)/.12;
                    else frac=clamp((t-(.01*due-.18))/.12,0.,1.);
                    if(k==0 && deck)for(int s:{10,11})setPosition(s,3.4,0);
                }
                if(cut)frac=1.;else if(turn>=0)frac=clamp((.01*turn+.92-t)/.12,0.,1.);
            }
            double f=.5*(1-cos(PI*frac)),v=.5*PI*rate*sin(PI*frac);
            if(m->body_mass[m->jnt_bodyid[ids[10]]]>100){
                setPosition(10,3.4*f,3.4*v);setPosition(11,3.4*f,3.4*v);
            }else{
                // Equal travel linkage, spring and damper shared by the two jaws.
                int j=ids[10],l=ids[11];
                double x=.5*(d->qpos[m->jnt_qposadr[j]]+d->qpos[m->jnt_qposadr[l]]);
                double vel=.5*(d->qvel[m->jnt_dofadr[j]]+d->qvel[m->jnt_dofadr[l]]);
                if((x<=0&&vel<0)||(x>=3.4&&vel>0))vel=0;
                x=clamp(x,0.,3.4);
                for(int s:{10,11}){
                    setPosition(s,x,vel);
                    d->qfrc_applied[m->jnt_dofadr[ids[s]]]=60000*(3.4*f-x)-600*vel;
                }
            }
        }
        // Remove only particles that are already well beyond the open test rig.
        for(int i=0;i<n;++i){
            double *pos=d->qpos+nq-7*(i+1),*v=d->qvel+m->nv-6*(i+1);
            if(pos[2]<-65){pos[2]=-100-40*i;fill(v,v+6,0.);}
        }
        if(k%stride==0)copy(d->qpos,d->qpos+nq,record+nq*frame++);
        if(k==steps || (live && done>=0 && k>=done*tick))break;
        mj_step(m,d);

        if(limit){
            // Project contact forces into opposing, mechanically linked cam motion.
            double ca=cos(a),sb=sin(a-b);
            double inertia=reflected+2*rail*(radius*radius*ca*ca+lift*lift*sb*sb);
            double halfPrime=rail*(-radius*radius*sin(2*a)+lift*lift*sin(2*(a-b)));
            double load=0;
            for(int j=0;j<=1;j++){
                const double sgn=j==1?-1.:1.;
                load+=sgn*(radius*ca*d->qfrc_constraint[m->jnt_dofadr[ids[4+2*j]]]
                       -lift*sb*d->qfrc_constraint[m->jnt_dofadr[ids[5+2*j]]]);
            }
            // g mm^2/s^2. Gravity cancels between rails of equal mass. Variable inertia feed-forward.
            const double ff=halfPrime*omega*omega;
            const double request=inertia*(command-omega)/.004+ff;
            const double drive=clamp(request,-limit,limit);
            const double next=omega+dt*(drive+load-ff)/inertia;
            report[10]=max(report[10],abs(load)*1.e-6);
            report[11]=max(report[11],abs(drive)*1.e-6);
            report[12]+=abs(request)>limit?dt:0;
            report[13]=max(report[13],abs(omega)/nominal);
            report[14]=min(report[14],omega/nominal);
            slow=command>.8*nominal && omega<.2*nominal?slow+dt:0;
            report[15]=max(report[15],slow);
            report[16]+=dt*max(0.,omega*drive)*1.e-6;
            report[17]+=dt*(command>.99*nominal && omega<.95*nominal);
            report[19]=omega/nominal;
            report[20]=theta/(2*PI);
            report[21]=max(report[21],abs(omega-command)/nominal);
            report[22]+=dt*omega*load*1.e-6;
            if(!isfinite(next) || abs(next)>10*nominal)fail=-41;
            theta+=dt*.5*(omega+next);
            omega=next;
        }
        int pinch=0;
        double sumF[10][12]={};
        auto accumulate=[&](int zone,const mjContact& c,int a,int b,double N,double approach){
            double* row=report+1120+16*zone;
            if(N>row[0]){row[0]=N;row[1]=t;row[2]=c.geom[0];row[3]=c.geom[1];mju_copy3(row+4,c.pos);}
            row[7]=max(row[7],-c.dist);
            row[8]=max(row[8],approach);
            
            double* slip=report+1340+10*zone;
            int c0=c.efc_address;
            double tx=d->efc_force[c0+1]*1.e-6, ty=d->efc_force[c0+2]*1.e-6;
            double vx=d->efc_vel[c0+1],vy=d->efc_vel[c0+2];
            double T=hypot(tx,ty);
            slip[0]=max(slip[0],T);
            slip[1]+=T*dt*1000;
            slip[2]+=max(0.,-(tx*vx+ty*vy))*dt;
            slip[3]=max(slip[3],hypot(vx,vy));
            if(N>=row[0]){slip[4]=approach;slip[5]=T;}
            if(slip[6]==0)slip[6]=t;
            slip[7]=max(slip[7],T/N);
            slip[8]+=max(0.,tx*vx+ty*vy)*dt;
            slip[9]=max(slip[9],fabs(N-d->efc_force[c0]*1.e-6));
    row[9]+=N*dt*1000.;       // mN s, sum positive normal impulses
            row[10]+=N*approach*dt;    // mJ, compressive work only
            if(a>=0)sumF[zone][a]+=N;
            if(b>=0)sumF[zone][b]+=N;
        };
        for(auto &ns:normals)ns.clear();
        for(int j=0;j<d->ncon;j++){
            auto&c=d->contact[j];
            int g0=c.geom[0],g1=c.geom[1];
            int a=m->geom_bodyid[g0]-(m->nbody-n),b=m->geom_bodyid[g1]-(m->nbody-n);
            int g=a<0?g0:g1;
            bool pair=a>=0 && b>=0, stair=!pair && g>=116 && g<=140;
            bool wing=!pair && g>=114 && g<=115;
            if(!(a>=0 || b>=0) || !(wing || stair || c.pos[1]<-21.675))continue;
            if(c.efc_address>=0){
                double wrench[6];mj_contactForce(m,d,j,wrench);
                double N=max(0.,wrench[0])*1.e-6;
                if(N>0){
                    double approach=max(0.,-d->efc_vel[c.efc_address]);
                    accumulate(0,c,a,b,N,approach);
                    accumulate(t>=.20?7:9,c,a,b,N,approach);
                    accumulate(stair?2:wing?3:pair?4:g==113?5:6,c,a,b,N,approach);
                    if(stair||wing){
                        accumulate(1,c,a,b,N,approach);
                        if(t>=.20)accumulate(8,c,a,b,N,approach);
                    }
                }
            }
            // 1 N = 10^6 g mm / s^2. Look for opposing contacts on the same body.
            if(turn>=0 && c.efc_address>=0){
                for(int h:{0,1})if(m->geom_bodyid[c.geom[h]]==m->jnt_bodyid[ids[8]] && m->geom_bodyid[c.geom[1-h]]>=m->nbody-n){
                    double wrench[6];mj_contactForce(m,d,j,wrench);
                    report[77]=max(report[77],wrench[0]*1e-6);
                    report[78]=max(report[78],-c.dist);
                    report[79]+=max(0.,wrench[0]*1e-6)*dt;
                }
            }
            if(c.efc_address>=0 && d->efc_force[c.efc_address]>=500000){
                for(int h:{0,1}){
                    int p=m->geom_bodyid[c.geom[h]]-(m->nbody-n);
                    if(p<0)continue;
                    // In the same geometry ordering, both contact frames have the same sign.
                    for(auto other:normals[p]){
                        double sign=other[3];
                        if((h?1.:-1.)*sign*mju_dot3(c.frame,other)<-.5)pinch |= 1<<p;
                    }
                    // Store the directions in pill coordinates by sign.
                    static thread_local double cache[2048][4];
                    int idx=j*2+h;
                    if(idx<2048){mju_copy3(cache[idx],c.frame);cache[idx][3]=h?1.:-1.;normals[p].push_back(cache[idx]);}
                }
            }
            if(-c.dist>maxPen){
                maxPen=-c.dist;worstTime=t;worstA=c.geom[0];worstB=c.geom[1];
            }
            if(ids[8]>=0 && (live?turn>=0:t>=start) && d->qpos[m->jnt_qposadr[ids[8]]] <= PI/4 && c.dist<0){
                for(int h:{0,1}) if(m->geom_bodyid[c.geom[h]]==m->jnt_bodyid[ids[8]]){
                    int pill=m->geom_bodyid[c.geom[1-h]]-(m->nbody-n);
                    if(pill>=0)stats[7+pill]=1;
                }
            }
            if(k==0)initial=max(initial,-c.dist);
            if(first<0 && c.dist<=0)first=t;
        }
        for(int i=0;i<n;i++){
            for(int zone=0;zone<10;zone++){
                double* row=report+1120+zone*16;
                if(sumF[zone][i]>row[11]){row[11]=sumF[zone][i];row[12]=t;row[13]=i;}
                if(sumF[zone][i]>=.5)row[14]+=dt*1000;
                if(sumF[zone][i]>0)row[15]+=dt*1000;
            }
            const double *p=d->qpos+nq-7*(n-i);
            if(p[1]>=-28 && p[2]>=13 && p[2]<=43.5 && report[1300+i]==0)
                report[1300+i]=t+dt;
            if(ids[8]>=0 && p[2]<-32 && !crossed[i]){
                crossed[i]=1;
                double* event=report+23+3*i;
                event[0]=t+m->opt.timestep;event[1]=p[0];event[2]=p[1];
                if(fabs(p[0])<24 && p[1]>-15.2 && p[1]<20)stats[7+n+i]=t+m->opt.timestep;
            }
            dwell[i]=(pinch&(1<<i))?dwell[i]+1:0;
            if(dwell[i]*m->opt.timestep>stats[7+2*n]){
                stats[7+2*n]=dwell[i]*m->opt.timestep;
                report[1320]=t;report[1321]=i;mju_copy3(report+1322,p);
                stats[8+2*n]=p[2]>43 && p[1]<-40?1:p[1]<-21.675?2:p[2]>22?3:4;
            }
            const double *v=d->qvel+m->nv-6*(i+1);
            if(!isfinite(v[0]+v[1]+v[2]))fail=-1;
            maxV=max(maxV,sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]));
        }
        if(d->time<t-.001 || !isfinite(maxV) || maxV>4000)fail=-1;
        if(maxPen>.75)fail=-40;
        if(fail)break;
    }
    stats[0]=maxPen;stats[1]=worstTime;stats[2]=first;stats[3]=worstA;stats[4]=worstB;stats[5]=initial;stats[6]=maxV;
    stats[9+2*n]=frame;
    if(fail)return fail;
    for(int i=0;i<mjNWARNING;i++)if(d->warning[i].number>0)return -2-i;
    return frame;
}

