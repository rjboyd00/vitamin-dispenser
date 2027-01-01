"""A linked pair of opposed slides with a shared spring, effective mass and viscous damping."""
from changes_261231_1602 import *
import trials_261231_1602 as driver
import loader_261231_1601 as writer
SPRING_BINARY=ROOT/'build/spring_261231_1604'

def compliant(source):
    def put(key,value):
        nonlocal source
        assert source.count(key)==1,key
        source=source.replace(key,value)
    put('    V pos[7],vel[7];', '''    V pos[7],vel[7];
    double slideReaction=0; // generalized load in g mm/s²
    bool elastic=false;
    static constexpr double slideMass=5.; // g referred to one inward displacement
    ''')
    put('if(pair)inv+=invMass(b[j],arm2,n);','''if(pair)inv+=invMass(b[j],arm2,n);
        if(elastic && group>=5)inv+=n.x*n.x/slideMass;''')
    put('        a.F+=f;a.T+=','''        if(elastic && group>=5)slideReaction+=(group==5?-f.x:f.x);
        a.F+=f;a.T+=''')
    put('    void sliders(double t){','''    double command=0,travel=0,slideSpeed=0;
    void updateSlide(){
        // Each 1 mm of travel moves both fingers 1 mm toward the center.
        // N/mm and N s/mm converted to g mm/s². Hard stops at 0 and 3.4 mm.
        double force=120000.*(command-travel)-1200.*slideSpeed+slideReaction;
        slideSpeed+=p.dt*force/slideMass;travel+=p.dt*slideSpeed;
        if(travel<=0){travel=0;slideSpeed=max(slideSpeed,0.);}
        if(travel>=stroke){travel=stroke;slideSpeed=min(slideSpeed,0.);}
        if(!isfinite(travel)||!isfinite(slideSpeed))throw runtime_error("invalid slide state");
    }
    void sliders(double t){''')
    put('        pos[5]={a*stroke,0,0};','''        if(elastic){
            command=a*stroke;
            pos[5]={travel,0,0};pos[6]=pos[5]*(-1.);
            vel[5]={slideSpeed,0,0};vel[6]=vel[5]*(-1.);
            return;
        }
        pos[5]={a*stroke,0,0};''')
    put('>>pulseCycles>>stroke;', '>>pulseCycles>>stroke;elastic=stroke<0;stroke=abs(stroke);')
    put('        integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);','''        slideReaction=0;
        integrate({0,p.side*a*cos(ph),-9810+a*sin(ph)},drive);
        if(elastic)updateSlide();''')
    return source

def setup():
    driver.BIN=engine.BIN=SPRING_BINARY
    if not SPRING_BINARY.exists():writer.compile_solver(compliant,SPRING_BINARY)
    for base in variants:
        name=base.name+'_spring'
        parent=base.name+'_fork'
        add(name,STAGES[QUARTER],base=QUARTER)
        settings[name]=settings[QUARTER];cores[name]=cores[QUARTER]
        CHANGES[name]=CHANGES[parent]
        assert engine.walls(name,'H24')==engine.walls(parent,'H24')
    nominal=engine.motion
    def motion(name):
        v=nominal(name)
        if name.endswith('_spring'):v[-1]*=-1
        return v
    engine.motion=motion

SPRINGS=[g.name+'_spring'for g in variants]
if __name__=='__main__':
    setup()
    run_many('springs',SPRINGS,DEVELOP,workers=int(sys.argv[1]) if len(sys.argv)>1 else 12)
