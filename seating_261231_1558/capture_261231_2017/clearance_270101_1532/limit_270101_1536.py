"""Finite-stroke variants with matched position limits, and entry-triggered bounded recovery."""
from mouth_270101_1535 import *
import shutil
def build():
    code=(OUT_J/'stroke_270101_1508.cpp').read_text()
    def edit(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    edit('int due=160,','const double travel=cfg[44]; const int deadline=int(cfg[45]);\n    int due=deadline?deadline:160,')
    # Do not consume a retry until a pill has arrived. Stop on a missing entry.
    edit('if(seen<0 && detect && (!high||h<180))','if(seen<0 && detect && (!deadline||h<=deadline) && (!high||h<180))')
    edit('if(live && trigger && h<140)due=', 'if(deadline) due=max(110,h+20); else if(live && trigger && h<140)due=')
    edit('}else if(!blocked && attempt<tries', '}else if(deadline && seen<0){done=h+5;row[8]=1;}else if(!blocked && attempt<tries')
    edit('const double qopen=', 'if(deadline && seen<0)f=0;\n            const double qopen=')
    edit('if(qopen>0)f=(qopen+(3.4-qopen)*f)/3.4;', 'if(qopen>0)f=(qopen+(travel-qopen)*f)/travel;')
    edit('x>=3.4','x>=travel');edit('clamp(x,0.,3.4)','clamp(x,0.,travel)')
    edit('60000*(3.4*f-x)','60000*(travel*f-x)')
    # In the neutral, pre-armed state allow an earlier or later sweep to the loading position.
    edit('goal=(early?t<.02:tt<-.88)?','goal=(early?t<.02:tt<-.88+cfg[46])?')
    path=K/'travel_270101_1536.cpp'
    inc=K/'exposure_270101_1444.hpp'
    if not inc.exists():shutil.copyfile(OUT_J/inc.name,inc)
    assert inc.read_bytes()==(OUT_J/inc.name).read_bytes()
    if not path.exists():
        with path.open('x')as f:f.write(code)
    assert path.read_text()==code
    func=engine(path);func.argtypes=observe.argtypes
    return func
travel=build()
@dataclass(frozen=True)
class Travel(Bank):
    stroke:float=3.4
    deadline:int=205
    shift:float=0.
    pulse:int=0
    amplitude:float=.55
    rock:float=0.
class Sensor(Motion):
    def settings(self,c):
        p=self.profile
        assert 3.39<=p.stroke<=4.0 and p.deadline in (0,205) and not p.return_deg and p.delay==0
        assert self.s.model.body_mass[-self.s.n-1]<100 and self.opt.mode in (0,4)
        cfg=super().settings(c)
        cfg[10]=round(p.stroke-.10,5)
        cfg[16]=p.pulse;cfg[18]=p.amplitude;cfg[5]=p.rock
        return cfg+[p.stroke,p.deadline,p.shift]
    def solver(self,*args):return travel(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def trial(self):
        r=Check.trial(self)
        p=self.profile
        x,st,ev,status=self.arrays;m=self.s.model
        left=x[:,m.joint('gl').qposadr[0]];right=x[:,m.joint('gr').qposadr[0]]
        assert np.allclose(left,right) and min(left)>-.001 and max(left)<p.stroke+.001
        assert r['end']<460 and not r['unresolved']
        cut=10.1-2*(p.stroke-.10)
        short=bool(r['turn']>=0 and r['gap_turn']>=cut-1.e-10)
        assert not short or r['gap_turn']>=cut-1.e-8
        r.update(minimum_stroke_mm=float(min(left)),peak_stroke_mm=float(max(left)),nominal_gap=round(10.1-2*p.stroke,4),
                 short=short,guarded_pass=bool(r['safe_check']and not short))
        if r['turn']>=0:
            i=int(r['turn'])
            assert abs(10.1-left[i]-right[i]-r['gap_turn'])<.0001
        return r
old=Travel('sweepV75',deadline=0)
wait=Travel('wait')
tight=Travel('gap24',stroke=3.85)
limits=[old,wait,tight,Travel('gap27',stroke=3.70),Travel('gap22',stroke=3.95),
      replace(tight,name='tightOld',deadline=0),replace(tight,name='flare24',throat=2.10),
      replace(tight,name='steep24',bevel=-1.15),replace(tight,name='biased24',offset=.65),
      replace(tight,name='biasedL24',offset=-.65)]
phases=[Travel('early120',shift=-.120),Travel('early60',shift=-.060),Travel('late60',shift=.060),
        Travel('late120',shift=.120),Travel('late200',shift=.20),Travel('early25',shift=-.025),
        Travel('late25',shift=.025),Travel('pulse',pulse=1),Travel('back',pulse=2),
        Travel('reverse',pulse=3),Travel('rock6',rock=6.),Travel('rock12',rock=12.)]
def test(job,arms,off=438000000,face=ref,implementation=Sensor):
    return compare(job,arms,off,face=face,impl=implementation)
if __name__=='__main__':
    mode=sys.argv[1]
    candidates={'gap':limits,'phase':phases}[mode]
    run_study(plans(learn_ids,[0]),mode+'_270101_1536',lambda job:test(job,candidates),6)
