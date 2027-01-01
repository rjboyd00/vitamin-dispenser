"""Add observer channels to the archived solver. No changes to its drive or contact law."""
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent
BIN=HERE.parent/'build'/'seating_261231_1559'
def compile_solver():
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
    BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra','-I',str(HERE),'-x','c++','-','-o',str(BIN)],input=text,text=True,check=True)
if __name__=='__main__':compile_solver()
