"""Separate drum loading and release rates. Keep checks and timing in physical units."""
from stairs_270101_1541 import *
import hashlib,shutil
def build():
    src=(OUT_J/'stroke_270101_1508.cpp').read_text()
    def edit(a,b):
        nonlocal src
        assert src.count(a)==1
        src=src.replace(a,b)
    edit('    int frame=0,','''    const double loadRate=cfg[44], discharge=cfg[45];
    const int ticks=int(cfg[46]);
    int frame=0,''')
    edit('done=turn+106;', 'done=turn+106+ticks;')
    edit('double speed=clamp(80*(goal-d->qpos[idx]),-4.2,4.2);','''const double maxRate=turn<0?loadRate:discharge;
            double speed=clamp(80*(goal-d->qpos[idx]),-maxRate,maxRate);
            report[82]=max(report[82],abs(d->qvel[dof]));
            if(turn>=0)report[83]=max(report[83],abs(d->qvel[dof]));''')
    edit('r<=79 &&','r<=79+ticks &&')
    edit('(.01*turn+.92-t)', '(.01*turn+.92+.01*ticks-t)')
    edit('x=clamp(x,0.,3.4);','''x=clamp(x,0.,3.4);
                if(seen>=0 && turn<0 && attempt==0)
                    report[84]=max(report[84],vel);''')
    edit('crossed[i]=1;', '''crossed[i]=1;
                const double *v=d->qvel+m->nv-6*(n-i);
                const double speed0=sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);
                report[85]=max(report[85],speed0);report[86]=max(report[86],-v[2]);''')
    target=D/'rate_270101_1542.cpp'
    header=D/'exposure_270101_1444.hpp'
    if not header.exists():shutil.copyfile(OUT_J/header.name,header)
    assert header.read_bytes()==(OUT_J/header.name).read_bytes()
    if not target.exists():
        with target.open('x')as f:f.write(src)
    assert target.read_text()==src
    f=engine(target);f.argtypes=observe.argtypes
    return f
paced=build()
@dataclass(frozen=True)
class Rate:
    name:str
    hz:float=18.
    jaw:float=75.
    index:float=4.2
    release:float=4.2
    @property
    def extra(self): return int(np.ceil(100*np.pi*(1/self.release-1/4.2)))
normal=Rate('normal')
def jaw(ms):return Rate('jaw'+str(ms),jaw=ms)
def rotor(v):return Rate('out'+str(v),release=v)
class Measured(Motion):
    def __init__(self,*args,rate,**kw):
        self.rate=rate
        super().__init__(*args,**kw)
    def settings(self,c):
        cfg=super().settings(c)
        p=self.rate
        assert len(cfg)==44 and 0<=p.extra<=40
        return cfg+[p.index,p.release,p.extra]
    def solver(self,*args):return paced(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def trial(self):
        r=super().trial()
        x,st,ev,stats=self.arrays
        assert r['end']<460 and self.base.drive()[1]==self.rate.hz
        j=r['turn'];u=r['seen']
        if j>=0:assert r['end']==j+106+self.rate.extra
        r.update(stair_hz=self.rate.hz,jaw_ms=self.rate.jaw,index_rate=self.rate.index,release_rate=self.rate.release,
            drum_max_rad_s=stats[82],released_max_rad_s=stats[83],jaw_initial_max_mm_s=stats[84],
            outlet_mm_s=stats[85],downward_mm_s=stats[86],elapsed_s=r['end']*.01,
            release_delay_ms=(float(r['first_fall'])*1000-10*j if j>=0 and r['lower'] else ''),
            before_turn=hashlib.sha256(x[:j+1 if j>=0 else len(x)].tobytes()).hexdigest()[:20],
            before_seen=hashlib.sha256(x[:u+1 if u>=0 else len(x)].tobytes()).hexdigest()[:20])
        return r
def trial_rate(job,setting,off=438000000,face=ref):
    profile=replace(immediate,name=setting.name,closure=setting.jaw*.001)
    r,=compare(job,[profile],off,ctrl=replace(guarded,hz=setting.hz),impl=partial(Measured,rate=setting),face=face)
    return r
def each(job,rates,off=438000000):
    out=[trial_rate(job,p,off)for p in rates]
    assert len({r['pose']for r in out})==1
    return out
def check_base(row,refrow):
    differences=[k for k in refrow if k!='arm'and refrow[k]!=('' if row[k]is None else str(row[k]))]
    assert not differences,(row['seed'],differences)
def control(job):
    r=each(job,[normal,rotor(3.5),rotor(2.8),jaw(110),jaw(150),Rate('in3.2',index=3.2)])
    check_base(r[0],archive[key(r[0])])
    assert len({t['before_turn'] for t in r[:3]})==1
    return r
if __name__=='__main__':
    archive={key(r):r for r in read_data(OUT_J,'wing')if r['arm']=='sweepV75'}
    run_jobs(plans(group17,[0]),'rates_270101_1542',control,7)

