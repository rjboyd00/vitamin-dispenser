"""Instrument the unchanged 3-insert mechanism and score, then compare the same starts at one altered contact time constant."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
K=ROOT.parent/'clutch_270101_1243'
sys.path.insert(0,str(K))
from holdout_270101_1300 import *
import broad_270101_1249 as broad
from collections import Counter
from threading import local
from contextlib import contextmanager
def build():
    src=source.read_text()
    def swap(before,after):
        nonlocal src
        assert src.count(before)==1,before
        src=src.replace(before,after)
    swap('extern "C" int simulate','''static thread_local double *trace;
extern "C" void connect_trace(double *buf){trace=buf;}
extern "C" int simulate''')
    swap('crossed[i]=1;','''crossed[i]=1;
        double* event=report+23+3*i;
        event[0]=t+m->opt.timestep;event[1]=p[0];event[2]=p[1];''')
    swap('int pinch=0;','''int pinch=0;
        int pairA[12]={},pairB[12]={};double forceA[12]={},forceB[12]={};
        static thread_local double cache[2048][6];''')
    swap('static thread_local double cache[2048][4];','')
    swap('cache[idx][3]=h?1.:-1.;','''cache[idx][3]=h?1.:-1.;
        cache[idx][4]=c.geom[1-h];cache[idx][5]=d->efc_force[c.efc_address]*1.e-6;''')
    swap('pinch |= 1<<p;', '''{pinch |= 1<<p; pairA[p]=int(other[4]);pairB[p]=c.geom[1-h];forceA[p]=other[5];forceB[p]=d->efc_force[c.efc_address]*1.e-6;}''')
    swap('if(-c.dist>maxPen){','''const int phase=c.pos[2]>43 && c.pos[1]<-40?3:c.pos[1]<-21.675?4:c.pos[2]>22?5:6;
            const int clock=t<.25?7:t<.75?8:turn<0?9:10;
            auto log_contact=[&](int q){
                double *w=trace+q*12;
                if(-c.dist>w[0]){
                    w[0]=-c.dist;w[1]=t;w[2]=c.geom[0];w[3]=c.geom[1];
                    mju_copy3(w+4,c.pos);w[7]=c.efc_address>=0?d->efc_force[c.efc_address]*1.e-6:0;
                }
                if(-c.dist>.25){if(w[9]==0)w[8]=t;w[9]++;w[10]=t;}
            };
            log_contact(0);log_contact(phase);log_contact(clock);
            if(-c.dist>maxPen){''')
    swap('stats[7+2*n]=dwell[i]*m->opt.timestep;','''stats[7+2*n]=dwell[i]*m->opt.timestep;
                double *w=trace+12;w[0]=dwell[i]*dt;w[1]=t;w[2]=pairA[i];w[3]=pairB[i];
                mju_copy3(w+4,p);w[7]=forceA[i];w[8]=forceB[i];w[9]=i;''')
    cpp=ROOT/'trace_270101_1307.cpp';binary=cpp.with_suffix('.dylib')
    if not cpp.exists() or src!=cpp.read_text() or not binary.exists():
        cpp.write_text(src)
        subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(cpp),
                str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(binary)],check=True)
    a=ct.CDLL(str(binary));f=a.simulate;f.argtypes=broad.wide.argtypes;f.restype=ct.c_int
    a.connect_trace.argtypes=[ct.c_void_p];a.connect_trace.restype=None
    broad.wide=f
    return a
sensor=build()
def naming(m,j):
    g=m.geom(int(j));b=m.body(g.bodyid[0]);jnt=b.jntadr[0]
    if g.name.startswith('geom'):return 'tablet'
    if jnt>=0:
        k=m.joint(jnt).name
        if k in ('ly','ry'):return 'stair'
        if k in ('gl','gr'):return 'jaw'
        return k
    if j<17:return 'bottle'
    if b.id>0:return 'wing'
    if j==113:return 'web'
    if j in (21,22,23):return 'ramp'
    return 'frame'
def pair(s,q):
    return '+'.join(sorted(naming(s.model,j) for j in q[2:4])) if q[0] else ''
def collect():
    rows=[]
    for panel,offset,name in [('screen',90000000,'shared_270101_1256.csv.gz'),('holdout',100000000,'holdout_270101_1300.csv.gz')]:
        for r in csv.DictReader(gzip.open(K/name,'rt')):
            option=r.get('option','shared' if r.get('fixed')=='True' else 'custom')
            if option=='shorten':continue
            r.update(panel=panel,offset=offset,option=option)
            rows.append(r)
    return rows
def run_one(job):
    ref,mode=job
    n=int(ref['case']);label=ref['load'];rep=int(ref['rep']);us=float(ref['us']);offset=ref['offset']
    obj=globals()[ref['hardware']]
    s=fixture(n,label,rep,us,obj)
    if mode=='half_pair':
        # Tablet priority is 0, all other surfaces are 1. Only tablet/tablet contacts see this change.
        for j in range(s.n):s.model.geom('geom'+str(j)).solref[0]=.0005
    elif mode=='half_wall':
        s.model.geom_solref[s.model.geom_priority>0,0]=.0005
    elif mode=='half_all':s.model.geom_solref[:,0]=.0005
    else:assert mode=='reference'
    tr=Inspect(s,n,label,rep,us,1,offset);log=np.zeros((11,12))
    sensor.connect_trace(log.ctypes.data)
    result=tr.inspect(debounce)
    x,st,ev,report=tr.arrays
    assert abs(log[0,0]-st[0])<1e-10 and abs(log[1,0]-st[-3])<1e-10
    assert result['pose']==ref['pose'] and result['seed']==int(ref['seed'])
    if mode=='reference':
        for k in 'outcome overlap_flag pinch_flag max_overlap_mm opposing_ms lower lower_ids lower_s prefix turn success'.split():
            assert ref[k]==str(result[k]),(ref['case'],k,ref[k],result[k])
    row={k:ref[k] for k in 'panel case shape load rep us seed pose hardware insert option'.split()}
    row.update(mode=mode)
    row.update({k:result[k] for k in 'outcome overlap_flag pinch_flag max_overlap_mm opposing_ms pinch_zone lower lower_s lower_ids unsafe_command early strict_broad no_warning_one one prefix turn success solver_code stall inhibit intact_check'.split()})
    for tag,w in zip(['peak','pinch'],log[:2]):
        q=[w[1],pair(s,w),int(w[2]),int(w[3]),*w[4:7],w[7]]
        row.update({tag+'_'+k:(round(v,7) if isinstance(v,float)else v) if w[0] else '' for k,v in zip('s parts a b x y z force_N'.split(),q)})
    row.update(first_overshoot_s=log[0,8] if log[0,9] else '',last_overshoot_s=log[0,10] if log[0,9] else '',
        pinch_start_s=round(log[1,1]-log[1,0]+s.dt,7) if log[1,0] else '',
        pinch_other_N=round(log[1,8],6) if log[1,0] else '',pinch_tablet=int(log[1,9]) if log[1,0] else '')
    for tag,w in zip('hopper stairs transfer rotor startup feeding before_turn after_turn'.split(),log[3:]):
        row[tag+'_peak_mm']=round(w[0],7)
        row[tag+'_flag']=bool(w[9])
    return row
def execute(jobs,path):
    with ThreadPoolExecutor(3) as pool,open(ROOT/path,'x') as out:
        w=None
        for j,q in enumerate(pool.map(run_one,jobs)):
            if not w:w=csv.DictWriter(out,fieldnames=list(q));w.writeheader()
            w.writerow(q);out.flush()
            if not j%10:print(j,len(jobs),q['panel'],q['case'],q['mode'],q['peak_parts'],q['peak_s'],flush=True)
if __name__=='__main__':
    rows=collect()
    flagged=[q for q in rows if q['pinch_flag']=='True' or q['option']=='shared' and q['overlap_flag']=='True']
    flagged.sort(key=lambda q:(q['pinch_flag']!='True',q['panel']!='screen',q['load']!='solo'))
    execute([(r,'reference') for r in flagged],'contacts_270101_1307.csv')
