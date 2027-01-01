// Time integration for the stage fixtures. Drive coordinates are restored each substep.
#include <mujoco/mujoco.h>
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
constexpr double PI = 3.14159265358979323846;
extern "C" int segment(int begin,const mjModel*m,mjData*d,int n,int steps,int stride,int mode,double hz,int phase,double beta,double radius,double lift,double start,double duration,double *record,double *stats){
    int ids[12]; const char* names[]={"hl","hr","rot","brush","ly","lz","ry","rz","drum","gate","gl","gr"};
    for(int i=0;i<12;i++) ids[i]=mj_name2id(m,mjOBJ_JOINT,names[i]);
    auto setPosition=[&](int i,double x,double v){int j=ids[i];if(j>=0){d->qpos[m->jnt_qposadr[j]]=x;d->qvel[m->jnt_dofadr[j]]=v;}};
    int frame=0, nq=m->nq, fail=0;
    double maxPen=0, maxV=0, first=-1, worstTime=0, worstB=0, initial=0, worstA=0;
    vector<int> dwell(n),crossed(n);
    vector<vector<const double*>> normals(n);
    for(int k=begin;k<=steps;++k){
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
            if(k==0) d->qpos[idx]=-65*PI/180;
            double goal=tt<-.88?-65*PI/180:tt<0?0:PI;
            double speed=clamp(80*(goal-d->qpos[idx]),-4.2,4.2);
            d->qfrc_applied[dof]=clamp(5000000*(speed-d->qvel[dof]),-12000000.,12000000.);
        }
        if(ids[9]>=0 || ids[10]>=0){
            double tt=t-start;
            double frac=0,rate=0;
            if(tt>=-.16&&tt<=.32){
                if(tt<-.04){frac=(tt+.16)/.12;rate=1./.12;}
                else if(tt<=.20){frac=1;}
                else {frac=(.32-tt)/.12;rate=-1./.12;}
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
        if(k==steps)break;
        mj_step(m,d);
        int pinch=0;
        for(auto &ns:normals)ns.clear();
        for(int j=0;j<d->ncon;j++){
            auto&c=d->contact[j];
            // 1 N = 10^6 g mm / s^2. Look for opposing contacts on the same body.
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
            if(ids[8]>=0 && t>=start && d->qpos[m->jnt_qposadr[ids[8]]] <= PI/4 && c.dist<0){
                for(int h:{0,1}) if(m->geom_bodyid[c.geom[h]]==m->jnt_bodyid[ids[8]]){
                    int pill=m->geom_bodyid[c.geom[1-h]]-(m->nbody-n);
                    if(pill>=0)stats[7+pill]=1;
                }
            }
            if(k==0)initial=max(initial,-c.dist);
            if(first<0 && c.dist<=0)first=t;
        }
        for(int i=0;i<n;i++){
            const double *p=d->qpos+nq-7*(n-i);
            if(ids[8]>=0 && p[2]<-32 && !crossed[i]){
                crossed[i]=1;
                if(fabs(p[0])<24 && p[1]>-15.2 && p[1]<20)stats[7+n+i]=t+m->opt.timestep;
            }
            dwell[i]=(pinch&(1<<i))?dwell[i]+1:0;
            if(dwell[i]*m->opt.timestep>stats[7+2*n]){
                stats[7+2*n]=dwell[i]*m->opt.timestep;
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
