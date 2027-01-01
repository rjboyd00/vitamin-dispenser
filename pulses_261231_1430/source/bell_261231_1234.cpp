#include "feed_contacts_261230_1531.hpp"
#include <iomanip>
#include <deque>
#include <fstream>
#include <sstream>
constexpr double pi=3.141592653589793;
struct Rig:ContactModel{
    double ramp=0,realRadius=0;
    double env=1,t0=-1,drive=0,span,seat;
    int count=0,passId=-1,seatId=-1,arrival=-1;
    double atLip[32]={},angleLip[32]={},closeAngle=-1;
    string stop;
    ofstream trace;
    double freq=0,ry=0,rz=0,phase=0,lift=0,push=0,releaseTime=0,driveTime=0;
    int control=0,probe=-1;
    double firstNose[32]={},yawNose[32]={},pitchNose[32]={},entry[32]={},align[32]={};
    double yaw(V u)const{return atan2(abs(u.x),abs(u.y))*180/pi;}
    double pitch(V u)const{return asin(min(1.,abs(u.z)))*180/pi;}
    double crest[32]={},near20[32]={};
    double startBurst=-2; int bursts=0;
    void offsets(double t){
        if(!activeMask)return;
        double w=2*pi*freq,cs=cos(w*t),sn=sin(w*t);
        double a=1,ad=0;
        if(control==1){ // Only activate following a completed empty turn.
            double elapsed=t-releaseTime;
            if(!releaseTime || elapsed<0){a=0;}
            else if(elapsed<.1){a=.5-.5*cos(pi*elapsed/.1);ad=5*pi*sin(pi*elapsed/.1);}
        }
        for(int k=1;k<=2;k++){
            double s=k==1?sn:(phase==-1?-sn:sn),c=k==1?cs:(phase==-1?-cs:cs);
            if(k==2 && phase!=1 && phase!=-1){
                s=sin(w*t+phase*pi/180);c=cos(w*t+phase*pi/180);
            }
            double speed=w;
            if(abs(control)>=10 && abs(control)<100){
                // theta = phi + e sin(phi). Same path, changing angular speed.
                double e=control/100.,ang=w*t+((k==2 && phase==-1)?pi:0.);
                speed=w*(1+e*cos(ang));
                double theta=ang+e*sin(ang);
                s=sin(theta);c=cos(theta);
            }
            double up=c,down=s;
            if(control>=1000){
                // Incline the orbit so that the return is lower during backward travel.
                double beta=(control-1000)*pi/180;
                up=c*cos(beta)+s*sin(beta);
                down=s*cos(beta)-c*sin(beta);
            }
            pos[k]={0,a*ry*s,a*rz*up}; vel[k]={0,ry*(ad*s+a*speed*c),rz*(ad*up-a*speed*down)};
        }
        pos[3]={0,0,lift*.5*a*(1-cs)};vel[3]={0,0,lift*.5*(ad*(1-cs)+a*w*sn)};
        if(lift>0 && control>=1000){
            double ratio=lift,slope=0;
            if(push<0){
                // Ideal clutch. Floor count is the test signal. No additional force on capsules.
                double length=2/freq;
                if(t>.25 && t-startBurst>.28 && activeNow<=-push && it%(25000/p.stepsUs)==0){
                    startBurst=t;bursts++;
                }
                double d=t-startBurst;
                ratio=0;
                if(d<length && d>=0){
                    double ang=2*pi*d/length;
                    ratio=lift*.5*(1-cos(ang));slope=lift*pi/length*sin(ang);
                }
            }else if(push>0){
                // Drum cam engages the rail follower near -120 deg during return.
                // Coupling is zero when the drum is parked at -65 or at the load position.
                double halfwidth=push*pi/180;
                double u=remainder(theta+2*pi/3,2*pi)*pi/halfwidth;
                ratio=0;
                if(abs(u)<pi){
                    ratio=.5*lift*(1+cos(u));
                    slope=-.5*lift*sin(u)*omega*pi/halfwidth;
                }
            }
            if(lift>10){ // Symmetric bell crank. Each wing travels toward center by up to stroke mm.
                double stroke=lift-10, e=ratio/lift, de=slope/lift;
                double f=.5*(1+pos[1].y/ry), df=.5*vel[1].y/ry;
                double inward=stroke*(1-e*f), speed=-stroke*(de*f+e*df);
                pos[3]={inward,0,0};pos[4]={-inward,0,0};
                vel[3]={speed,0,0};vel[4]={-speed,0,0};
                return;
            }
            pos[3]=pos[1]*ratio;vel[3]=vel[1]*ratio+pos[1]*slope;
        }
        pos[4]={0,push*.5*a*(1-cs),0};vel[4]={0,push*.5*(ad*(1-cs)+a*w*sn),0};
    }
#include "measure_261231_1227.hpp"
    void record(){
        if(!trace.is_open() || it%int(round(.005/p.dt)))return;
        trace<<it*p.dt<<','<<theta;
        for(auto &a:b)trace<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z<<','<<a.u.x<<','<<a.u.y<<','<<a.u.z;
        for(int k=1;k<=4;k++)trace<<','<<pos[k].y<<','<<pos[k].z;
        trace<<'\n';
    }
    void step(double goal){
        double t=it*p.dt;
        double rel=fmod(theta+pi/2,2*pi)-pi/2;
        int on=0;
        if(abs(rel)<.03){
            if(cos(goal)>.99955){
                if(t0<0)t0=t;
                on=t-t0<p.cutoff;
            }
        }else{
            if(rel<-.05)t0=-1;
            on=(rel<0||rel>4.45);
        }
        env+=clamp(on-env,-p.dt/.07,p.dt/.07);
        double a=p.amp*9810*env,ph=2*pi*p.rate*t+p.phase;
        if(it%(2500/p.stepsUs)==0){
            double target=clamp(80*(goal-theta),-p.speed,p.speed);
            drive=clamp(5e6*(target-omega),-p.limit,p.limit);
        }
        if(ramp>0)p.r=realRadius-.15*max(0.,1-t/ramp);
        offsets(t);
        integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);
        for(int i=0;i<p.n;++i){
            auto& a=b[i];
            if(a.out)continue;
            double nose=a.x.y+p.h*abs(a.u.y)+p.r;
            if(nose>=p.lipY-20 && a.x.z+p.r+p.h*abs(a.u.z)<88){
                if(!near20[i])near20[i]=it*p.dt;
                if(nose>=p.lipY-9 && !crest[i])crest[i]=it*p.dt;
            }
            if(nose>=p.lipY && !firstNose[i]){firstNose[i]=it*p.dt;yawNose[i]=yaw(a.u);pitchNose[i]=pitch(a.u);}
            if(a.x.y>=p.lipY-12 && !entry[i]){entry[i]=it*p.dt;align[i]=yaw(a.u);}
            if(watching){
                auto &o=obs[i];o.ymin=min(o.ymin,a.x.y);o.ymax=max(o.ymax,a.x.y);
                o.zmin=min(o.zmin,a.x.z);o.zmax=max(o.zmax,a.x.z);
            }
            if(a.x.y>=p.lipY && !atLip[i]){atLip[i]=it*p.dt;angleLip[i]=acos(min(1.,abs(a.u.y)))*180/pi;}
            if(a.x.z<=-29 && !a.passed){
                if(abs(a.x.x)>7||abs(a.x.y)>15.2)throw runtime_error("missed chute");
                a.passed=true;
            }
            if(a.x.z<=-32){
                if(!a.passed)throw runtime_error("missed detector");
                a.out=true;count++;passId=i;
            }
            if(abs(a.x.x)>31||a.x.y>21||a.x.y< -80||(a.x.z<1&&a.x.y< -16)||a.x.z>146)
                throw runtime_error("body outside enclosure");
        }
        measure();
        if(trace.is_open()){offsets(it*p.dt);record();}
    }
    void hold(double goal,double duration){for(int j=0;j<lround(duration/p.dt);j++)step(goal);}
    void turn(double goal){
        int ticks=round(.2/p.dt),n=round((abs(goal-theta)/p.speed+1.1)/p.dt),limited=0;
        deque<pair<double,int>> window;
        for(int k=0;k<n;k++){
            step(goal);limited+=drive>=.9*p.limit;
            window.push_back({theta,limited});
            if((int)window.size()>ticks){
                auto [th,base]=window.front();window.pop_front();
                if(theta-th<2*pi/180 && limited-base>=.9*ticks){stop="stall";return;}
            }
            if(abs(goal-theta)<.002&&abs(omega)<.3)return;
        }
        stop="timeout";
    }
    void closure(){
        arrival=seatId=-1;closeAngle=-1;
        for(int i=0;i<p.n;++i){
            auto& a=b[i];if(a.out)continue;
            if(atLip[i]&&(arrival<0||atLip[i]<atLip[arrival]))arrival=i;
            if(!stop.empty())continue;
            V lo=a.x-a.u*p.h,hi=a.x+a.u*p.h;
            double radial=max(hypot(lo.x,lo.z),hypot(hi.x,hi.z))+p.r;
            if(radial<=22.55 && max(abs(lo.y),abs(hi.y))+p.r<=span*.5+.05
               && min(lo.z,hi.z)-p.r>=seat-.05 && min(lo.y,hi.y)-p.r>=p.lipY){
                seatId=i;closeAngle=acos(min(1.,abs(a.u.y)))*180/pi;
            }
        }
    }
    string diag(){
        ostringstream r;r<<setprecision(10);
        double best=-1e5;probe=-1;
        int entered=0,noses=0;
        for(int i=0;i<p.n;i++)if(!b[i].out){
            auto &a=b[i];double y=a.x.y+abs(a.u.y)*p.h+p.r;
            if(y>best){best=y;probe=i;}
            if(entry[i])entered++;
            if(firstNose[i])noses++;
        }
        if(probe<0)throw runtime_error("empty bottle");
        auto &a=b[probe];auto &o=obs[probe];
        r<<','<<probe<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z<<','<<best<<','<<best-p.lipY<<','<<yaw(a.u)<<','<<pitch(a.u)
          <<','<<o.ymax-o.ymin<<','<<o.zmax-o.zmin<<','<<a.x.y-o.initial.y<<','<<entered<<','<<noses;
        for(double v:o.imp)r<<','<<v*1000;
        for(double v:o.resist)r<<','<<v*1000;
        int id=-1,clear=0,t20=0,t9=0;double front=-1e5;
        for(int i=0;i<p.n;++i){
            if(near20[i]>0)t20++;
            if(crest[i]>0)t9++;
            auto& v=b[i];
            if(v.out || v.x.z+p.r+p.h*abs(v.u.z)>=88)continue;
            clear++;
            double tip=v.x.y+abs(v.u.y)*p.h+p.r;
            if(tip>front){front=tip;id=i;}
        }
        r<<','<<id<<','<<clear<<','<<t20<<','<<t9<<','<<(clear?front-p.lipY:-999);
        if(id>=0){
            auto &v=b[id];auto &g=obs[id];
            r<<','<<v.x.x<<','<<v.x.y<<','<<v.x.z<<','<<yaw(v.u)<<','<<pitch(v.u)<<','<<g.ymax-g.ymin<<','<<v.x.y-g.initial.y;
        }else for(int k=0;k<7;k++)r<<",-999";
        return r.str();
    }
    void dispense(){
        cin>>span>>seat>>ramp;realRadius=p.r;
        if(!cin)throw runtime_error("pocket dimensions missing");
        cin>>freq>>ry>>rz>>phase>>lift>>push>>control;
        for(auto &s:walls){
            cin>>s.group;
            if(s.group){
                if(s.group>4||s.rotor)throw runtime_error("bad group");
                s.padding=s.group<=2?max(abs(ry),abs(rz)):(s.group==3?(control>=1000?lift*max(abs(ry),abs(rz)):lift):push);
                if(s.group>=3 && lift>10)s.padding=lift-10;
                activeMask|=1u<<s.group;
            }
        }
        if(!cin)throw runtime_error("missing drive");
        offsets(0);record();hold(p.initial,.48);
        double initialFeed=feedFlag;
        if(count)throw runtime_error("release before first command");
        cout<<"turn,status,drops,exited,pinch_ms,peak_opposed_N,peak_mm,rotor_mm,initial_mm,settle_mm,max_speed_mm_s,start_s,closure_s,end_s,first_lip,first_deg,seat,seat_deg,time_lip_s,pending";
        for(int z=0;z<=8;z++)cout<<",Ns"<<z<<",mJ"<<z<<",peakN"<<z;
        cout<<",lead,x,y,z,nose,overlip,yaw,pitch,dy,dz,advance,entered,noses";
        for(auto t:{"contact","resist"})for(auto g:{"base","left","right","toe","roof","throat","rotor","hopper","other","pair"})cout<<','<<t<<'_'<<g;
        cout<<",deck_id,deck_n,n20,n9,tip,tx,ty,tz,plan,elev,range_mm,net_mm,feed_ms,feed_peak_N,pad_peak_N,startup_ms";
        cout<<",on_stair,in_stage,through,visitors,cleared,peak_on,samples,stair_sum,over7,zero_on,suspension_ticks,empty_suspension,bursts,crossings";
        cout<<'\n';
        double first=overlap;
        for(int k=0;k<p.nt;k++){
            double goal=2*pi*k,start=it*p.dt;
            overlap=opp=rotOverlap=flagTime=peakSpeed=0.;
            count=0;passId=-1;
            feedFlag=feedForce=peakPad=0;for(auto& a:b)a.duration=a.feedDuration=0;
            if(k)hold(goal+p.initial,.22);
            turn(goal);
            for(int i=0;i<p.n;i++){obs[i]=Window{};obs[i].initial=b[i].x;}
            watching=true;
            if(stop.empty())hold(goal,p.dwell);
            watching=false;
            string diagnostic=diag(),load=compartment();
            closure();double closureT=it*p.dt;
            if(stop.empty())turn(goal+pi);
            if(stop.empty()){hold(goal+pi,.13);turn(goal+2*pi+p.initial);}
            int pending=0;for(auto& a:b)pending+=a.passed&&!a.out;
            cout<<k+1<<','<<(stop.empty()?"complete":stop)<<','<<count<<','<<passId<<','
                <<flagTime*1000<<','<<opp<<','<<overlap<<','<<rotOverlap<<','<<initOverlap<<','<<first<<','
                <<sqrt(peakSpeed)<<','<<start<<','<<closureT<<','<<it*p.dt<<','<<arrival<<','
                <<(arrival<0?-1:angleLip[arrival])<<','<<seatId<<','<<closeAngle<<','
                <<(arrival<0?-1:atLip[arrival])<<','<<pending;
            for(int z=0;z<=8;z++)cout<<','<<impulse[z]<<','<<work[z]<<','<<peakContact[z];
            cout<<diagnostic<<','<<feedFlag*1000<<','<<feedForce<<','<<peakPad<<','<<initialFeed*1000<<',';
            cout<<load<<','<<peakOn<<','<<sampleCount<<','<<sumOn<<','<<highCount<<','<<emptyQueue<<','<<maxSuspended<<','<<supplyGap<<','<<bursts<<',';
            sampleCount=peakOn=sumOn=emptyQueue=highCount=supplyGap=0;
            for(int i=0;i<p.n;i++)if(entry[i]||firstNose[i])
                cout<<i<<':'<<entry[i]<<':'<<align[i]<<':'<<firstNose[i]<<':'<<yawNose[i]<<':'<<pitchNose[i]<<'|';
            cout<<'\n';
            if(!count&&!releaseTime)releaseTime=it*p.dt;
            impulse.fill(0);work.fill(0);peakContact.fill(0);
            if(!stop.empty())break;
        }
    }
    void bench(){
        // Positive mode is a fixed-duration contact test, optionally without gravity.
        V gravity;double duration;cin>>gravity>>duration;
        if(!cin)throw runtime_error("missing calibration settings");
        cout<<"t,x,z,vx,vz,wy,peak_mm\n";
        for(int i=0;i<=lround(duration/p.dt);++i){
            auto& a=b[0];
            cout<<i*p.dt<<','<<a.x.x<<','<<a.x.z<<','<<a.v.x<<','<<a.v.z<<','<<a.omega.y<<','<<overlap<<'\n';
            integrate(gravity,0);
        }
    }
};
int main(int argc,char** argv){
    try{
        ios::sync_with_stdio(false);cin.tie(nullptr);cout<<setprecision(11);
        Rig rig;rig.read(cin);
        if(argc==2){rig.trace.open(argv[1]);rig.trace<<setprecision(9);}
        if(rig.p.mode)rig.bench();else rig.dispense();
    }catch(exception& e){cerr<<e.what()<<'\n';return 1;}
    return 0;
}
