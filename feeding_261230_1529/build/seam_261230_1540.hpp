// Contact kernel. Internal units are g, mm, s. A new motion is integrated after each force evaluation.
#pragma once
#include <algorithm>
#include <vector>
#include <iostream>
#include <array>
#include <cmath>
#include <stdexcept>
using namespace std;
struct V {
    double x=0,y=0,z=0;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(double s)const{return {x*s,y*s,z*s};}
    V& operator+=(V b){return *this=*this+b;}
    V& operator-=(V b){return *this=*this-b;}
};
istream& operator>>(istream& in,V& v){return in>>v.x>>v.y>>v.z;}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
double sq(V a){return dot(a,a);}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V unit(V a){return a*(1/sqrt(sq(a)));}
V tangent(V a,V n){return a-n*dot(a,n);}
struct Frame{
    double c,s;
    V world(V p)const{return {c*p.x+s*p.z,p.y,-s*p.x+c*p.z};}
    V local(V p)const{return {c*p.x-s*p.z,p.y,s*p.x+c*p.z};}
};
struct Segment{V p,d;};
struct Nearest {V a,b;};
Nearest closest(Segment a, Segment b){
    V u=a.d,v=b.d,w=a.p-b.p;
    double A=sq(u),B=dot(u,v),C=sq(v),D=dot(u,w),E=dot(v,w);
    double det=A*C-B*B;
    double s=det>1e-12*A*C?clamp((B*E-C*D)/det,0.,1.):.5;
    double t=(E+B*s)/C;
    if(t<0){t=0;s=clamp(-D/A,0.,1.);}
    if(t>1){t=1;s=clamp((B-D)/A,0.,1.);}
    return {a.p+u*s,b.p+v*t};
}
struct Plane{V n;double offset;};
struct Hit{V p,n;double overlap;int key;};
struct Solid {
    int rotor,id,group=0; double padding=0;
    V low,high;
    vector<Plane> plane;
    vector<Segment> edge;
    void read(istream& in){
        int nf,ne; in>>rotor>>id>>low>>high>>nf>>ne;
        if(!in || nf<4 || ne<6)throw runtime_error("invalid solid");
        plane.resize(nf);edge.resize(ne);
        for(auto& f:plane)in>>f.n>>f.offset;
        for(auto& e:edge)in>>e.p>>e.d;
    }
    bool near(V c,V h,double r)const{
        return !(c.z-abs(h.z)>high.z+r||c.z+abs(h.z)<low.z-r||
                 c.y-abs(h.y)>high.y+r||c.y+abs(h.y)<low.y-r||
                 c.x-abs(h.x)>high.x+r||c.x+abs(h.x)<low.x-r);
    }
    bool inside(V p)const{
        for(auto f:plane)if(dot(f.n,p)+f.offset>2e-6)return false;
        return true;
    }
    // Interior face projection or the minimum over all convex edges.
    // Two tips share a face when a nearly parallel capsule rests on it.
    int find(V c,V h,double r, Hit *out) const {
        double sep=-1e10,dh=0;
        V n;
        for(auto f:plane){
            double s=dot(f.n,h),d=dot(f.n,c)+f.offset-abs(s);
            if(d>=r)return 0;
            if(d>sep){sep=d;n=f.n;dh=s;}
        }
        V nearTip=(dh>=0?c-h:c+h);
        if(inside(nearTip-n*sep)){
            int k=dh>=0?0:1;
            out[0]={nearTip-n*(.5*(r+sep)),n,r-sep,k};
            double other=sep+2*abs(dh);
            V farTip=dh>=0?c+h:c-h;
            if(other<r && inside(farTip-n*other)){
                out[1]={farTip-n*(.5*(r+other)),n,r-other,1-k};return 2;
            }
            return 1;
        }
        double best=r*r;Nearest pair{};
        Segment a{c-h,h*2};
        for(auto e:edge){
            Nearest q=closest(a,e);
            double d=sq(q.a-q.b);
            if(d<best){best=d;pair=q;}
        }
        if(best>=r*r || best<1e-16)return 0;
        double dist=sqrt(best); n=(pair.a-pair.b)*(1/dist);
        out[0]={pair.a-n*(.5*(r+dist)),n,r-dist,2};
        return 1;
    }
};
struct Body{
    V x,u,v,L,omega,F,T;
    bool out=false,passed=false;
    int duration=0,feedDuration=0;
    V forceBy[40];
    int flags[40]={},seen[40],count=0;
    void normal(int idx,V force,int it){
        if(flags[idx]!=it){seen[count++]=idx;forceBy[idx]=force;flags[idx]=it;}
        else forceBy[idx]+=force;
    }
    double opposing(int it,int motor){
        if(flags[motor]!=it)return 0;
        V m=forceBy[motor];double p=sq(m),best=0;
        if(p<1e-8)return 0;
        for(int j=0;j<count;++j){
            if(seen[j]==motor)continue;
            V a=forceBy[seen[j]];double d=dot(m,a),q=sq(a);
            if(d<0 && 4*d*d>p*q)best=max(best,min(p,q));
        }
        return sqrt(best)*1e-6;
    }
};
struct History{V shift; int last=-1;};
struct Params{
    int n,stepsUs,mode,nt;
    double mass,r,h,kn,zeta,wallMu,pairMu,rr,amp,lipY,initial,speed,cutoff,dwell,rate,limit,side,phase;
    double dt,It,Ia;
    void read(istream& in){
        in>>n>>stepsUs>>mode>>nt>>mass>>r>>h>>kn>>zeta>>wallMu>>pairMu>>rr>>amp>>lipY>>initial
          >>speed>>cutoff>>dwell>>rate>>limit>>side>>phase;
        if(!in||n<1||n>32||h<=0||r<=0||stepsUs<=0||10000%stepsUs)throw runtime_error("invalid input");
        // stepsUs in 0.1 microsecond ticks, chosen to divide the motor period of 250 us.
        if(2500%stepsUs)throw runtime_error("incompatible motor clock");
        dt=stepsUs*1e-7;
        double cyl=mass*2*h/(2*h+4*r/3),cap=mass-cyl;
        Ia=(.5*cyl+.4*cap)*r*r;
        It=cyl*(r*r/4+h*h/3)+cap*(.4*r*r+h*h+.75*h*r);
        kn*=1000;limit*=1e9;
    }
};
// A capsule's segment always remains inside this conservative search envelope.
// Rebuild when either end moves by more than the skin distance, in the solid frame.
struct Neighborhood {
    vector<int> ids;
    V priorX, priorH;
    bool valid=false;
    void update(const vector<Solid>& walls,int rotor,V c,V h,double radius){
        if(valid && sq(c-priorX)+sq(h-priorH) < .5)return;
        valid=true;priorX=c;priorH=h;ids.clear();
        for(int j=0;j<(int)walls.size();++j)
            if(walls[j].rotor==rotor && walls[j].near(c,h,radius+1.0+walls[j].padding))ids.push_back(j);
    }
};
struct Law{double kn,zeta,mu,rr;};
int materialZone(const Solid& g,const Hit& q){
    int i=g.id;
    if(!g.rotor){
        if(i>=59 && i<=61)return 1;
        if(i==58 || (i>=62&&i<=64))return 2;
        if(i>=65 && i<=67)return 3;
        if(i==55)return 4;
        if((i>=69&&i<=71)||(i>=95&&i<=97))return 5;
        return 0;
    }
    // Recover the point on the solid from the midpoint of the overlap, BEFORE rotating.
    V v=q.p+q.n*(.5*q.overlap);
    if(v.x*v.x+v.z*v.z>=21.95*21.95)return 8;
    if(i==121 && q.n.z>.999999 && abs(q.n.y)<1e-5)return 6;
    if(i==125||i==129)return v.y*q.n.y<0 ? 7:8;
    return 7;
}
struct Window{
    V initial;
    double ymin=1e4,ymax=-1e4,zmin=1e4,zmax=-1e4,imp[10]={},resist[10]={};
    int contacts=0;
    void add(int k,double fn,V n,double dt){
        imp[k]+=fn*dt*1e-6;resist[k]+=max(0.,-n.y)*fn*dt*1e-6;
    }
};
struct ContactModel {
    V pos[5],vel[5];
    Window obs[32];
    bool watching=false;
    double feedFlag=0,feedForce=0,peakPad=0;
    unsigned activeMask=0;
    int kind(int id,int z){
        if(z==1)return id==59?0:(id==60?1:2);
        if(z==2)return 3;
        if(z==3)return 4;
        if(z==4||z==5)return 5;
        if(z>=6)return 6;
        return id<55?7:8;
    }
    Neighborhood nearby[32][2];
    array<Law,9> law;
    array<double,9> impulse{},work{},peakContact{};
    double fullRadius=0;

    Params p;
    vector<Body> b;
    vector<Solid> walls;
    vector<History> memory;
    int stride,it=0;
    double theta=0,omega=0,torque=0;
    double overlap=0,rotOverlap=0,opp=0,flagTime=0,initOverlap=0,peakSpeed=0;
    static constexpr double Id=11500.;
    void read(istream& in){
        p.read(in);b.resize(p.n);
        for(auto& a:b){
            in>>a.x>>a.u>>a.v>>a.omega;
            a.u=unit(a.u);a.L=a.omega*p.It+a.u*((p.Ia-p.It)*dot(a.u,a.omega));
        }
        int n;in>>n;walls.resize(n);
        for(auto& s:walls)s.read(in);
        if(!in)throw runtime_error("truncated geometry");
        stride=p.n+3*n;memory.resize(stride*p.n);
        theta=p.initial;fullRadius=p.r;
        law[0]={p.kn,p.zeta,p.wallMu,p.rr};
        for(int z=1;z<=8;z++){
            auto &a=law[z];in>>a.kn>>a.zeta>>a.mu>>a.rr;
            if(!in || a.kn<=0 || a.mu<0 || a.rr<0)throw runtime_error("bad zone setting");
            a.kn*=1000;
        }
    }
    double invMass(Body& a,V arm,V n){
        V ax=cross(arm,n);double u=dot(ax,a.u);
        return 1/p.mass+sq(ax)/p.It+u*u*(1/p.Ia-1/p.It);
    }
    void force(int i,int j,int key,Hit hit,int zone=0,int group=0,int id=-1){
        // Exact tangencies can differ by a few floating point units after an axis reversal.
        // Avoid a full dashpot impulse at a numerically zero penetration (mm).
        if(hit.overlap<=1e-13)return;
        Body& a=b[i];V n=hit.n,arm=hit.p-a.x;
        bool pair=j<p.n,rot=j==p.n+1;
        V arm2=pair?hit.p-b[j].x:hit.p;
        V w=pair?b[j].omega:V{0,rot?omega:0,0};
        V rel=a.v+cross(a.omega,arm)-cross(w,arm2);
        if(pair)rel-=b[j].v;else if(group)rel-=vel[group];
        double vn=dot(rel,n),inv=invMass(a,arm,n);
        if(pair)inv+=invMass(b[j],arm2,n);
        if(rot){double k=cross(arm2,n).y;inv+=k*k/Id;}
        const auto &m=law[zone];double scale=sqrt(m.kn/inv);
        double fn=m.kn*hit.overlap-2*m.zeta*scale*vn;
        if(it==1)initOverlap=max(initOverlap,hit.overlap);
        overlap=max(overlap,hit.overlap);
        if(rot)rotOverlap=max(rotOverlap,hit.overlap);
        if(fn<=0)return;
        if(watching){
            if(pair){obs[i].add(9,fn,n,p.dt);obs[j].add(9,fn,n*(-1),p.dt);}
            else obs[i].add(kind(id,zone),fn,n,p.dt);
        }
        if(group)peakPad=max(peakPad,fn*1e-6);
        if(!pair){
            impulse[zone]+=fn*p.dt*1e-6;
            work[zone]+=max(0.,-vn)*fn*p.dt*1e-6;
            peakContact[zone]=max(peakContact[zone],fn*1e-6);
        }
        V vt=rel-n*vn;
        History &mem=memory[i*stride+key];
        V xi=mem.last==it-1?tangent(mem.shift,n):V{};
        xi+=vt*p.dt;
        double kt=m.kn*(2./7),gt=.18*scale,cap=fn*(pair?p.pairMu:m.mu);
        V tang=xi*kt+vt*gt;
        if(sq(tang)>cap*cap){
            tang=tang*(cap/sqrt(sq(tang)));
            xi=(tang-vt*gt)*(1/kt);
        }
        mem={xi,it};
        V normal=n*fn,f=normal-tang;
        V roll=tangent(a.omega-w,n);
        double effectiveR=pair?.5*p.r:p.r;
        V torqueR=roll*(-m.rr*fn*effectiveR/sqrt(sq(roll)+.1*.1));
        a.F+=f;a.T+=cross(arm,f)+torqueR;
        a.normal(j,normal,it);
        if(pair){
            Body& c=b[j];c.F-=f;c.T-=cross(arm2,f)+torqueR;
            c.normal(i,normal*(-1),it);
        }else if(rot)torque-=cross(arm2,f).y+torqueR.y;
    }
    void integrate(V gravity,double motor){
        ++it;torque=motor;
        Frame y{cos(theta),sin(theta)};
        for(auto& a:b){
            a.F=gravity*p.mass;a.T={};a.count=0;
        }
        for(int i=0;i<p.n;i++){
            Body& a=b[i];if(a.out)continue;
            V h=a.u*p.h;
            for(int j=i+1;j<p.n;j++){
                Body& t=b[j];
                if(t.out||sq(t.x-a.x)>4*(p.h+p.r)*(p.h+p.r))continue;
                V m=t.u*p.h;
                auto near=closest({a.x-h,h*2},{t.x-m,m*2});
                V s=near.a-near.b;
                if(sq(s)<4*p.r*p.r){
                    double dist=sqrt(sq(s));
                    if(dist<1e-9)throw runtime_error("intersecting capsule axes");
                    force(i,j,j,{(near.a+near.b)*.5,s*(1/dist),2*p.r-dist,0});
                }
            }
            V cr=y.local(a.x),hr=y.local(h);
            Hit kept[64];int owners[64];int nKept=0;
    
            for(int rot=0;rot<2;rot++){
                V c=rot?cr:a.x,dh=rot?hr:h;
                auto& list=nearby[i][rot];
                list.update(walls,rot,c,dh,fullRadius);
                for(int l:list.ids){
                    auto& g=walls[l];
                    V center=g.group?c-pos[g.group]:c; if(!g.near(center,dh,p.r))continue;
                    Hit hits[2];int count=g.find(center,dh,p.r,hits);
                    for(int u=0;u<count;u++){
                        auto &q=hits[u];
                        int z=materialZone(g,q);
                        if(rot){q.p=y.world(q.p);q.n=y.world(q.n);}
                        if(g.group)q.p+=pos[g.group];
                        if(q.overlap<=1e-13)continue;
                        int owner=g.group?1+g.group:rot;
                        // Coincident normals and contact points on one rigid body.
                        bool duplicate=false;
                        for(int jj=0;jj<nKept;jj++)
                            if(owners[jj]==owner && sq(kept[jj].p-q.p)<1e-8 && sq(kept[jj].n-q.n)<1e-8){duplicate=true;break;}
                        if(duplicate)continue;
                        if(nKept==64)throw runtime_error("contact overflow");
                        owners[nKept]=owner;kept[nKept++]=q;
                        force(i,p.n+(g.group?1+g.group:rot),p.n+l*3+q.key,q,z,g.group,g.id);
                    }
                }
            }
        }
        for(auto& a:b){
            if(a.out)continue;
            double v=a.opposing(it,p.n+1);
            opp=max(opp,v);a.duration=v>=.5?a.duration+1:0;
            flagTime=max(flagTime,p.dt*a.duration);
            if(activeMask){
                double u=0;
                for(int k=1;k<=4;k++)if(activeMask&(1u<<k))u=max(u,a.opposing(it,p.n+1+k));
                feedForce=max(feedForce,u);a.feedDuration=u>=.5?a.feedDuration+1:0;
                feedFlag=max(feedFlag,p.dt*a.feedDuration);
            }
            a.v+=a.F*(p.dt/p.mass);a.x+=a.v*p.dt;
            a.L+=a.T*p.dt;
            // Axisymmetric angular momentum update. Spin contributes to surface slip.
            V du=cross(a.L,a.u)*(p.dt/p.It);
            a.u=unit(a.u+du+cross(a.L,du)*(.5*p.dt/p.It));
            a.omega=a.L*(1/p.It)+a.u*(dot(a.u,a.L)*(1/p.Ia-1/p.It));
            peakSpeed=max(peakSpeed,sq(a.v));
            if(!isfinite(sq(a.x)+sq(a.omega)) || sq(a.v)>1e8)throw runtime_error("divergence");
        }
        omega+=p.dt*torque/Id;theta+=p.dt*omega;
    }
};
