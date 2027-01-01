"""Change outward floor time alone. All interlocks and the return stay on their original clocks."""
import sys,gzip,csv
from pathlib import Path
OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(OUT.parent/p)for p in (
    'recovery_270101_1201','tipping_270101_1132','restore_270101_1132/guide_270101_0147',
    'restore_270101_1132/junction_270101_0121','lead_270101_0052','guide_270101_0024',
    'comb_261231_2350','crank_261231_2320','follower_261231_2247','start_261231_2229',
    'orient_261231_2202','loads_261231_2125','actuation_261231_2058','../discharge_261231_1933','.')]
from watch_270101_1202 import *
import watch_270101_1202 as w
OUT=Path(__file__).resolve().parent
import counts_270101_1206 as summary
def change():
    src=w.build()
    def patch(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    patch('static thread_local int action=0;', '''static thread_local int action=0;
static thread_local double span16=.090, floor16[7];
extern "C" void duration16(double t){span16=t;}
extern "C" void report16(double *out){copy_n(floor16,7,out);}''')
    patch('fill_n(stats13,12,0.);','fill_n(stats13,12,0.);fill_n(floor16,7,0.);')
    patch('move(3,.360,.090,block?0.:L+1.05);','''move(3,.360,span16,block?0.:L+1.05);
        if(!resetting)floor16[0]=max(floor16[0],abs(d->qvel[7]));''')
    patch('int stage=settling?', '''if(!settling && t>=.36 && !resetting && approved){
                    if(m->geom_bodyid[g]==m->jnt_bodyid[7]){
                        floor16[1]=max(floor16[1],load);
                        floor16[2]+=dt*load;
                    }
                    floor16[3]=max(floor16[3],load);
                    floor16[4]=max(floor16[4],-c.dist);
                }
                int stage=settling?''')
    patch('if(t>.3600001&&began[j]&&lastTop[j]>=-5&&z.hi.z< -5){',
          '''if(t>.3600001&&began[j]&&lastTop[j]>=-5&&z.hi.z< -5){
                    if(floor16[5]==0.){floor16[5]=t;floor16[6]=mju_norm3(d->qvel+offset+6*j);}''')
    return src

def install():
    src=change()
    path=OUT/'floor_270101_1547.cpp'
    if not path.exists():
        with path.open('x')as f:f.write(src)
    assert path.read_text()==src
    dest=path.with_suffix('.dylib')
    if not dest.exists():
        subprocess.run(['/usr/bin/clang++','-std=c++17','-pipe','-O3','-dynamiclib','-I'+str(lib/'include'),str(path),str(lib/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(lib),'-o',str(dest)],check=True)
    driver=ct.CDLL(str(dest))
    for key in 'brakes beginning ending pilot configure history cam instrument get_events initialize metrics trace optical opticalStats channels wheel schedule observe do_what measured select13 metrics13 save13'.split():
        source=getattr(w.rec,key)
        f=getattr(driver,key);f.restype=source.restype;f.argtypes=source.argtypes
    driver.duration16.argtypes=[ct.c_double];driver.report16.argtypes=[ct.c_void_p]
    driver.duration16.restype=driver.report16.restype=None
    stage.camlib=mod.drv=core.sim=core9.drv=cm.drv=base10.s9=measured.probe=joined.driver=w.rec=driver
    seat.driver=driver.pilot
    return driver
driver=install()
cols='floor_speed_mm_s floor_peak_N floor_impulse_Ns release_peak_N release_overlap_mm clear_at_s clear_speed_mm_s'.split()
@dataclass(frozen=True)
class Timed(w.Recover):
    duration:int=90
    def simulate(self,q,l,stress):
        m=q.model
        assert m.jnt_qposadr[7]==7 and m.geom('floor').bodyid[0]==m.jnt_bodyid[7]
        driver.duration16(self.duration*.001)
        old=q.run
        def measured_run(*args,**kw):
            row,t=old(*args,**kw)
            data=np.empty(7);driver.report16(data.ctypes.data)
            row.update({'obs_'+k:float(val) for k,val in zip(cols,data)})
            row['obs_floor_ms']=self.duration
            return row,t
        q.run=measured_run
        return super().simulate(q,l,stress)
tests=[Timed(**{**vars(w.baseline),'name':'long' if d==90 else 'open'+str(d)},duration=d) for d in (90,135,180)]
archive={(a['tag'],int(a['cmd'])):a for a in summary.readrows(w.HERE/'repeat_270101_1206.csv.gz')if a['variant']=='long'}
def paired(job):
    rows=w.evaluate(job,tests)
    for a in rows:
        if a['variant']=='long':
            old=archive[a['tag'],int(a['cmd'])]
            differences=[k for k in old if old[k]!=(''if a[k] is None else str(a[k]))]
            assert not differences,(a['tag'],differences[:4])
    first=[r for r in rows if int(r['cmd'])==1]
    assert len(first)==3 and len({(r['sensor_config'],r['trigger_s'],r['pose'])for r in first})==1
    return rows
if __name__=='__main__':
    if 'test'in sys.argv:
        for r in paired((2074,'last2',611,62.5)):
            print(r['variant'],r['outcome'],r['obs_floor_speed_mm_s'],r['obs_floor_peak_N'],r['obs_clear_at_s'])
    else:
        w.batch.ROOT=OUT
        tasks=w.grid(62.5,[611,612,613],w.allids)
        assert len(tasks)==246
        w.sweep('door_270101_1547.csv.gz',paired,tasks,7)

