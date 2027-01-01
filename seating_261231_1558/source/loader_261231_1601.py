"""Add observer channels to the archived solver. No changes to its drive or contact law."""
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent
BIN=HERE.parent/'build'/'landing_261231_1601'
def compile_solver(transform=None,output=BIN):
    text=(HERE/'orbits_261231_1433.cpp').read_text()
    def inject(a,b):
        nonlocal text
        assert text.count(a)==1,a
        text=text.replace(a,b)
    inject('    void step(double goal){',r'''
    // Gap is measured axially to the stationary lip. Positive = upstream.
    double gap0,gapmin,referenceAngle,leadAngle,centerZ,minDuringLoad,guardEnd;
    int other_n,other_hit,frontId,lowId,guarded,overAtStart,deepestId;
    bool guarding=false;
    void checkFollowers(bool atStart){
        double best=1e6;
        int next=-1,nOver=0;
        for(int i=0;i<p.n;i++)if(!b[i].out && i!=frontId){
            auto& a=b[i];
            double gap=p.lipY-(a.x.y+abs(a.u.y)*p.h+p.r);
            if(gap<best){best=gap; next=i;}
            if(gap<0)nOver++;
            if(a.flags[p.n+1]==it)other_hit=1;
        }
        if(atStart){gap0=best;other_n=next;overAtStart=nOver;}
        if(best<gapmin){gapmin=best;lowId=next;}
        guardEnd=(theta-referenceAngle)*180/pi;
        if(guardEnd>=45)guarding=false;
    }
    void beginGuard(double goal){
        frontId=seatId>=0?seatId:probe;
        centerZ=b[frontId].x.z;
        leadAngle=acos(min(1.,abs(b[frontId].u.y)))*180/pi;
        referenceAngle=goal;
        guarding=true;other_hit=0;gapmin=1.e6;lowId=-1;
        checkFollowers(true);
    }
    void step(double goal){''')
    inject('        measure();','''        if(guarding)checkFollowers(false);
        measure();''')
    inject('closure();double closureT=it*p.dt;', 'closure();double closureT=it*p.dt;beginGuard(goal);')
    inject('            int pending=0;', '            guarding=false;int pending=0;')
    inject('bursts,crossings','bursts,gap0,gapmin,other_n,closest_n,other_hit,others_over,guard_deg,front_id,front_deg,front_z,crossings')
    inject("<<bursts<<',';", """<<bursts<<','
                <<gap0<<','<<gapmin<<','<<other_n<<','<<lowId<<','<<other_hit<<','<<overAtStart<<','
                <<guardEnd<<','<<frontId<<','<<leadAngle<<','<<centerZ<<',';""")
    header=(HERE/'feed_contacts_261230_1531.hpp').read_text()
    header=header.replace('#pragma once','').replace('V pos[5],vel[5]','V pos[7],vel[7]').replace('k<=4;k++)if(activeMask','k<=6;k++)if(activeMask')
    inject('#include "feed_contacts_261230_1531.hpp"',header)
    inject('    // Gap is measured', (HERE/'monitor_261231_1601.hpp').read_text()+'    // Gap is measured')
    inject('if(s.group>4','if(s.group>6')
    inject('activeMask|=1u<<s.group;', 'if(s.group>=5)s.padding=stroke;activeMask|=1u<<s.group;')
    inject('cin>>freq>>ry>>rz>>phase>>lift>>push>>control>>pulseCycles;', 'cin>>freq>>ry>>rz>>phase>>lift>>push>>control>>pulseCycles>>stroke;')
    inject('        if(!activeMask)return;', '        sliders(t);if(!activeMask)return;')
    inject("        trace<<'\\n';", "        trace<<','<<pos[5].x<<'\\n';")
    inject('            watching=true;', '            lateralPeak=0;dwellStart=it*p.dt;fill(stableTicks,stableTicks+32,0);watching=true;')
    inject('        if(guarding)checkFollowers(false);', """        if(watching)landing();
        if(guarding)checkFollowers(false);
        if(stroke>0){
            for(auto &a:b) for(int k=5;k<=6;k++){
                int j=p.n+1+k;
                if(a.flags[j]==it)lateralPeak=max(lateralPeak,sqrt(sq(a.forceBy[j]))*1e-6);
            }
        }""")
    inject('            if(gap<best)',"""            // A lower bound on distance to the swept solid. Clear in either axis suffices.
            double z=a.x.z-abs(a.u.z)*p.h-p.r-22.;
            double axial=(-14.8-p.lipY)+gap;
            guardClear=min(guardClear,max(z,axial));
            if(gap<best)""")
    inject('guarding=true;other_hit=0;', 'resting=seatId<0?0:stableTicks[seatId];guardClear=1e6;guarding=true;other_hit=0;')
    inject('        checkFollowers(true);','        checkFollowers(true); initialClear=guardClear;')
    inject('front_z,crossings','front_z,settled_ms,clear0,clearmin,support_peak,crossings')
    inject("<<centerZ<<',';", "<<centerZ<<','<<1000*p.dt*resting<<','<<initialClear<<','<<guardClear<<','<<lateralPeak<<',';")
    BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra','-I',str(HERE),'-x','c++','-','-o',str(output)],input=transform(text) if transform else text,text=True,check=True)
if __name__=='__main__':compile_solver()
