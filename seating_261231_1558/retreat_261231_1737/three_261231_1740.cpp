// Local flat cassette rig, millimetres, grams, seconds. Three full rigid meshes.
// The interlock observes vertices. A real sensor would require separate validation.
#include <mujoco/mujoco.h>
#include <algorithm>
#include <cmath>
using namespace std;
static constexpr double PI=3.141592653589793;
struct Limits{ double minX=1e5,maxX=-1e5,minY=1e5,maxY=-1e5,minZ=1e5,maxZ=-1e5; };
extern "C" int test(const mjModel*m,mjData*d,const double*v,int nv,const double*setup,
                    const double*pose,double*out,double*frames,int every){
 const double L=setup[0], W=setup[1], H=setup[2], stroke=setup[3], preload=setup[4];
 const double t0=setup[5], hold=setup[6], draw=setup[7], dt=m->opt.timestep;
 const double t1=t0+hold,t2=t1+draw, decision=t2+.020, shut=decision+.04, release=shut+.020, end=release+.18;
 int first=m->nbody-3, f=0;
 if(m->nq!=25 || m->nv!=22 || first<=0)return -4;
 mj_resetData(m,d);copy(pose,pose+21,d->qpos+4);
 const int gate=mj_name2id(m,mjOBJ_GEOM,"blade");
 const int pad=mj_name2id(m,mjOBJ_GEOM,"shoe");
 auto limits=[&](int j){
   Limits a;const double *A=d->xmat+9*j,*p=d->xpos+3*j;
   for(int i=0;i<3*nv;i+=3){
      double x=p[0]+A[0]*v[i]+A[1]*v[i+1]+A[2]*v[i+2];
      double y=p[1]+A[3]*v[i]+A[4]*v[i+1]+A[5]*v[i+2];
      double z=p[2]+A[6]*v[i]+A[7]*v[i+1]+A[8]*v[i+2];
      a.minX=min(a.minX,x); a.maxX=max(a.maxX,x);a.minY=min(a.minY,y);a.maxY=max(a.maxY,y);
      a.minZ=min(a.minZ,z);a.maxZ=max(a.maxZ,z);
   }
   return a;
 };
 auto contains=[&](const Limits& a){
    return a.minX>=-W/2-.03 && a.maxX<=W/2+.03 && a.minY>=.02 && a.maxY<=L+.03 && a.minZ>=-.03 && a.maxZ<=H+.03;
 };
 bool ok=true,armed=false,open=false,safe=true;
 int length[3]={0,0};double ref=0;
 const int ns=lround(end/dt);
 for(int k=0;k<=ns;k++){
   double t=k*dt;
   auto slide=[&](int id,double start,double duration,double dist){
     double u=clamp((t-start)/duration,0.,1.);
     d->qpos[id]=dist*.5*(1-cos(PI*u));d->qvel[id]=dist*.5*PI*sin(PI*u)/duration;
   };
   slide(0,t1,draw,-stroke);
   if(preload==0||t<t0){d->qpos[1]=0;d->qvel[1]=0;}
   // A vertically guided 2 g shoe with force cap on the applied preload and viscous damping.
   double u=clamp((t-t0)/.018,0.,1.);
   d->qfrc_applied[1]=-preload*1e6*.5*(1.-cos(PI*u))-1700*d->qvel[1];
   slide(2,decision,.04,armed?-(H+.05):0.);
   slide(3,release,.090,open?L+.15:0.);
   mj_step(m,d);
   if(frames&&k%every==0){
      // mj_step exposes world poses at the beginning of this step.
      double *r=frames+f++*26;
      r[0]=t;copy(d->qpos,d->qpos+4,r+1);
      for(int j=0;j<3;j++){copy_n(d->xpos+3*(first+j),3,r+5+7*j);copy_n(d->xquat+4*(first+j),4,r+8+7*j);}
   }
   double normals[3][64][3];int count[3]={};bool pin[3]={};
   for(int i=0;i<d->ncon;i++){
      auto&c=d->contact[i];double depth=-c.dist;
      out[0]=max(out[0],depth);
      if(!k)out[1]=max(out[1],depth);
      if(c.efc_address<0)continue;
      double load=d->efc_force[c.efc_address]/1e6;
      if(c.geom[0]==gate||c.geom[1]==gate)out[2]=max(out[2],load);
      if(c.geom[0]==pad||c.geom[1]==pad)out[3]=max(out[3],load);
      if(load<.5)continue;
      for(int h:{0,1}){
         int p=m->geom_bodyid[c.geom[h]]-first;if(p<0)continue;
         double n[3];mju_scl3(n,c.frame,h?1:-1);
         for(int l=0;l<count[p];l++)if(mju_dot3(n,normals[p][l])<-.5)pin[p]=true;
         if(count[p]<64)mju_copy3(normals[p][count[p]++],n);
      }
   }
   for(int p=0;p<3;p++){length[p]=pin[p]?length[p]+1:0;out[4]=max(out[4],length[p]*dt);}
   if(d->time<t-.00001||out[0]>.75||out[1]>1e-5)return -1;
   for(int j=0;j<mjNWARNING;j++)if(d->warning[j].number)return -2;
   for(int j:{4,10,16})if(!isfinite(d->qvel[j]+d->qvel[j+1]+d->qvel[j+2])||mju_norm3(d->qvel+j)>4000)return -3;
   if(k==lround(t1/dt)){ref=limits(first+1).maxY;out[5]=ref;}
   if(k>=lround(t2/dt)&&k<=lround(release/dt)){
      auto a=limits(first),b=limits(first+1); b.maxY=max(b.maxY,limits(first+2).maxY);
      ok&=contains(a)&&b.maxY<=-.65;
      if(k==lround(decision/dt)){
        out[6]=a.minY;out[7]=b.maxY;out[8]=ref-b.maxY;
        out[9]=contains(a);out[10]=b.maxY<=-.65;
        armed=ok&&out[0]<=.25&&out[4]<.01;out[11]=armed;
        if(!armed)break;
      }
      if(k==lround(release/dt)){
        open=ok&&out[0]<=.25&&out[4]<.01&&out[2]<.5;
        out[12]=open;if(!open)break;
      }
   }
   if(open){
      // A trailing piece must never enter the sealed chamber as the floor retracts.
      auto b=limits(first+1),c=limits(first+2);
      safe&=c.maxY<=-.57 && c.minZ>=-.03;
      if(c.maxZ< -5)out[14]=1;
      safe&=b.maxY<=-.57 && b.minZ>=-.03;
      if(b.maxZ< -5)out[14]=1;
      if(!out[13]&&d->xpos[3*first+2]<-5&&limits(first).maxZ< -5)out[13]=t;
   }
 }
 out[15]=safe;out[16]=f;
 out[17]=open&&out[13]>0&&!out[14]&&safe&&out[0]<=.25&&out[2]<.5&&out[4]<.01;
 return 0;
}
