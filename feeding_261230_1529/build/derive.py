from pathlib import Path
d=Path('source')
h=(d/'contacts_261230_1440.hpp').read_text()
def mod(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
h=h.replace('[34]','[40]')
mod('int rotor,id;', 'int rotor,id,group=0; double padding=0;')
mod('int duration=0;', 'int duration=0,feedDuration=0;')
mod('walls[j].near(c,h,radius+1.0)', 'walls[j].near(c,h,radius+1.0+walls[j].padding)')
mod('struct ContactModel {',r'''struct Window{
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
    }''')
mod('Hit hit,int zone=0)', 'Hit hit,int zone=0,int group=0,int id=-1)')
mod('if(pair)rel-=b[j].v;', 'if(pair)rel-=b[j].v;else if(group)rel-=vel[group];')
mod('if(fn<=0)return;', '''if(fn<=0)return;
        if(watching){
            if(pair){obs[i].add(9,fn,n,p.dt);obs[j].add(9,fn,n*(-1),p.dt);}
            else obs[i].add(kind(id,zone),fn,n,p.dt);
        }
        if(group)peakPad=max(peakPad,fn*1e-6);''')
mod('if(!g.near(c,dh,p.r))continue;', 'V center=g.group?c-pos[g.group]:c; if(!g.near(center,dh,p.r))continue;')
mod('count=g.find(c,dh,p.r,hits);','count=g.find(center,dh,p.r,hits);')
mod('force(i,p.n+rot,p.n+l*3+q.key,q,z);', '''if(g.group)q.p+=pos[g.group];
                        force(i,p.n+(g.group?1+g.group:rot),p.n+l*3+q.key,q,z,g.group,g.id);''')
mod('a.v+=a.F*(p.dt/p.mass);', '''if(activeMask){
                double u=0;
                for(int k=1;k<=4;k++)if(activeMask&(1u<<k))u=max(u,a.opposing(it,p.n+1+k));
                feedForce=max(feedForce,u);a.feedDuration=u>=.5?a.feedDuration+1:0;
                feedFlag=max(feedFlag,p.dt*a.feedDuration);
            }
            a.v+=a.F*(p.dt/p.mass);''')
(d/'feed_contacts_261230_1531.hpp').write_text(h)
h=(d/'rig_261230_1440.cpp').read_text().replace('contacts_261230_1440.hpp','feed_contacts_261230_1531.hpp')
mod('    void record(){',r'''    double freq=0,ry=0,rz=0,phase=0,lift=0,push=0,releaseTime=0,driveTime=0;
    int control=0,probe=-1;
    double firstNose[32]={},yawNose[32]={},pitchNose[32]={},entry[32]={},align[32]={};
    double yaw(V u)const{return atan2(abs(u.x),abs(u.y))*180/pi;}
    double pitch(V u)const{return asin(min(1.,abs(u.z)))*180/pi;}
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
            pos[k]={0,a*ry*s,a*rz*c}; vel[k]={0,ry*(ad*s+a*w*c),rz*(ad*c-a*w*s)};
        }
        pos[3]={0,0,lift*.5*a*(1-cs)};vel[3]={0,0,lift*.5*(ad*(1-cs)+a*w*sn)};
        pos[4]={0,push*.5*a*(1-cs),0};vel[4]={0,push*.5*(ad*(1-cs)+a*w*sn),0};
    }
    void record(){''')
mod("        trace<<'\\n';",r"""        for(int k=1;k<=4;k++)trace<<','<<pos[k].y<<','<<pos[k].z;
        trace<<'\n';""")
mod('        integrate({0,p.side', '''        offsets(t);
        integrate({0,p.side''')
mod('        record();\n        for(int i=0;', '''        if(trace.is_open())offsets(it*p.dt);
        record();
        for(int i=0;''')
mod('            if(a.x.y>=p.lipY && !atLip[i])', '''            double nose=a.x.y+p.h*abs(a.u.y)+p.r;
            if(nose>=p.lipY && !firstNose[i]){firstNose[i]=it*p.dt;yawNose[i]=yaw(a.u);pitchNose[i]=pitch(a.u);}
            if(a.x.y>=p.lipY-12 && !entry[i]){entry[i]=it*p.dt;align[i]=yaw(a.u);}
            if(watching){
                auto &o=obs[i];o.ymin=min(o.ymin,a.x.y);o.ymax=max(o.ymax,a.x.y);
                o.zmin=min(o.zmin,a.x.z);o.zmax=max(o.zmax,a.x.z);
            }
            if(a.x.y>=p.lipY && !atLip[i])''')
mod('(a.x.z<22&&a.x.y< -16)', '(a.x.z<1&&a.x.y< -16)')
mod('    void dispense(){',r'''    string diag(){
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
        return r.str();
    }
    void dispense(){''')
mod('#include <fstream>','#include <fstream>\n#include <sstream>')
mod('        record();hold(p.initial,.48);', '''        cin>>freq>>ry>>rz>>phase>>lift>>push>>control;
        for(auto &s:walls){
            cin>>s.group;
            if(s.group){
                if(s.group>4||s.rotor)throw runtime_error("bad group");
                s.padding=s.group<=2?max(abs(ry),abs(rz)):(s.group==3?lift:push);
                activeMask|=1u<<s.group;
            }
        }
        if(!cin)throw runtime_error("missing drive");
        offsets(0);record();hold(p.initial,.48);
        double initialFeed=feedFlag;''')
mod('        double first=overlap;', '        double first=overlap;')
mod('        cout<<\'\\n\';\n        double first',r'''        cout<<",lead,x,y,z,nose,overlip,yaw,pitch,dy,dz,advance,entered,noses";
        for(auto t:{"contact","resist"})for(auto g:{"base","left","right","toe","roof","throat","rotor","hopper","other","pair"})cout<<','<<t<<'_'<<g;
        cout<<",feed_ms,feed_peak_N,pad_peak_N,startup_ms";
        for(int i=0;i<p.n;i++)cout<<",cross"<<i;
        cout<<'\n';
        double first''')
# Per-capsule first crossings encoded in one delimiter-safe field.
mod('for(int i=0;i<p.n;i++)cout<<",cross"<<i;', 'cout<<",crossings";')
mod('            for(auto& a:b)a.duration=0;', '            feedFlag=feedForce=peakPad=0;for(auto& a:b)a.duration=a.feedDuration=0;')
mod('            if(stop.empty())hold(goal,p.dwell);', '''            for(int i=0;i<p.n;i++){obs[i]=Window{};obs[i].initial=b[i].x;}
            watching=true;
            if(stop.empty())hold(goal,p.dwell);
            watching=false;
            string diagnostic=diag();''')
mod("            cout<<'\\n';\n            impulse",r'''            cout<<diagnostic<<','<<feedFlag*1000<<','<<feedForce<<','<<peakPad<<','<<initialFeed*1000<<',';
            for(int i=0;i<p.n;i++)if(entry[i]||firstNose[i])
                cout<<i<<':'<<entry[i]<<':'<<align[i]<<':'<<firstNose[i]<<':'<<yawNose[i]<<':'<<pitchNose[i]<<'|';
            cout<<'\n';
            if(!count&&!releaseTime)releaseTime=it*p.dt;
            impulse''')
(d/'drive_261230_1531.cpp').write_text(h)
