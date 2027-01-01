// An isolated capsule, open pocket held at zero, no shaker, no following pile.
#define main original_rig_main
#include "drive_261230_1531.cpp"
#undef main
struct Solo:Rig{
    void test(){
        cin>>span>>seat>>freq>>ry>>rz>>phase>>lift>>push>>control;
        for(auto &s:walls){
            cin>>s.group;
            if(s.group) {s.padding=max(abs(ry),abs(rz)); activeMask|=1u<<s.group;}
        }
        if(!cin||p.n!=1)throw runtime_error("input");
        auto &a=b[0];
        double t=0,dist=0,crest=0,tToe=-1,tEntry=-1,toeYaw=-1,lipYaw=-1,lipPitch=-1;
        int seen=0;double y0=0,z0=0,yaw0=0,pitch0=0;
        // Same settled state for forward and stationary fingers, then a 100 ms ramp.
        control=1;releaseTime=.5;
        int start=round(releaseTime/p.dt);
        for(int j=0;j<lround(3.5/p.dt);j++){
            t=j*p.dt;
            if(j==start){
                y0=a.x.y;z0=a.x.z;yaw0=yaw(a.u);pitch0=pitch(a.u);
            }
            theta=omega=0;offsets(t);integrate({0,0,-9810},0);
            if(abs(a.x.x)>17 || a.x.z<1 || a.x.y< -74 || a.x.y>14 || a.x.z>88)throw runtime_error("escaped");
            if(j<start)continue;
            dist=max(dist,a.x.y-y0);
            if(a.x.y>=p.lipY-12 && tToe<0){tToe=(j-start+1)*p.dt;toeYaw=yaw(a.u);crest=a.x.z-z0;}
            if(a.x.y+p.h*abs(a.u.y)+p.r>=p.lipY && tEntry<0){tEntry=(j-start+1)*p.dt;lipYaw=yaw(a.u);lipPitch=pitch(a.u);}
            if(a.x.y>p.lipY){closure();if(seatId==0)seen++;}
        }
        closure();
        cout<<"y0,z0,yaw0,pitch0,max_advance,net_advance,crest_rise,toe_time,toe_yaw,lip_time,lip_yaw,lip_pitch,seat_seconds,seated,peak_mm,feed_ms,feed_peak,init_mm,end_y,end_z,end_yaw\n";
        cout<<y0<<','<<z0<<','<<yaw0<<','<<pitch0<<','<<dist<<','<<a.x.y-y0<<','<<crest<<','<<tToe<<','<<toeYaw<<','<<tEntry<<','<<lipYaw<<','<<lipPitch<<','<<seen*p.dt<<','<<(seatId==0)<<','<<overlap<<','<<feedFlag*1000<<','<<feedForce<<','<<initOverlap<<','<<a.x.y<<','<<a.x.z<<','<<yaw(a.u)<<'\n';
    }
};
int main(){
    try{ios::sync_with_stdio(false);cout<<setprecision(11);Solo rig;rig.read(cin);rig.test();}
    catch(exception &e){cerr<<e.what();return 1;}return 0;
}
