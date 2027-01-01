#include "contacts_261230_1440.hpp"
#include <iomanip>
#include <deque>
#include <fstream>
constexpr double pi=3.141592653589793;
struct Rig:ContactModel{
    double ramp=0,realRadius=0;
    double env=1,t0=-1,drive=0,span,seat;
    int count=0,passId=-1,seatId=-1,arrival=-1;
    double atLip[32]={},angleLip[32]={},closeAngle=-1;
    string stop;
    ofstream trace;
    void record(){
        if(!trace.is_open() || it%int(round(.005/p.dt)))return;
        trace<<it*p.dt<<','<<theta;
        for(auto &a:b)trace<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z<<','<<a.u.x<<','<<a.u.y<<','<<a.u.z;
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
        integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);
        record();
        for(int i=0;i<p.n;++i){
            auto& a=b[i];
            if(a.out)continue;
            if(a.x.y>=p.lipY && !atLip[i]){atLip[i]=it*p.dt;angleLip[i]=acos(min(1.,abs(a.u.y)))*180/pi;}
            if(a.x.z<=-29 && !a.passed){
                if(abs(a.x.x)>7||abs(a.x.y)>15.2)throw runtime_error("missed chute");
                a.passed=true;
            }
            if(a.x.z<=-32){
                if(!a.passed)throw runtime_error("missed detector");
                a.out=true;count++;passId=i;
            }
            if(abs(a.x.x)>31||a.x.y>21||a.x.y< -80||(a.x.z<22&&a.x.y< -16)||a.x.z>146)
                throw runtime_error("body outside enclosure");
        }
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
    void dispense(){
        cin>>span>>seat>>ramp;realRadius=p.r;
        if(!cin)throw runtime_error("pocket dimensions missing");
        record();hold(p.initial,.48);
        if(count)throw runtime_error("release before first command");
        cout<<"turn,status,drops,exited,pinch_ms,peak_opposed_N,peak_mm,rotor_mm,initial_mm,settle_mm,max_speed_mm_s,start_s,closure_s,end_s,first_lip,first_deg,seat,seat_deg,time_lip_s,pending";
        for(int z=0;z<=8;z++)cout<<",Ns"<<z<<",mJ"<<z<<",peakN"<<z;
        cout<<'\n';
        double first=overlap;
        for(int k=0;k<p.nt;k++){
            double goal=2*pi*k,start=it*p.dt;
            overlap=opp=rotOverlap=flagTime=peakSpeed=0.;
            count=0;passId=-1;
            for(auto& a:b)a.duration=0;
            if(k)hold(goal+p.initial,.22);
            turn(goal);
            if(stop.empty())hold(goal,p.dwell);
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
            cout<<'\n';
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
}
