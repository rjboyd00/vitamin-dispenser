"""Add a half-second gravity settle before turning on the original shared-insert controller."""
from map_270101_1307 import *
import inspect,textwrap
def build_settle():
    code=(ROOT/'trace_270101_1307.cpp').read_text()
    def change(before,after):
        nonlocal code
        assert code.count(before)==1,before
        code=code.replace(before,after)
    change('for(int k=0;k<=steps;++k){','''const int pre=lround(.50/dt);
    for(int k=-pre;k<=steps;++k){''')
    change('if(limit){a=theta;w=omega;}','if(limit){a=theta;w=k<0 ? 0 : omega;}')
    change('if(k==0) d->qpos[idx]','if(k==-pre) d->qpos[idx]')
    change('if(k==0)initial','if(k==-pre)initial')
    change('if(k%stride==0)copy','''if(k==-pre)copy(d->qpos+nq-7*n,d->qpos+nq,trace+16*12);
        if(k==0){
           for(int i=0;i<n;i++){
               const double* vel=d->qvel+m->nv-6*(n-i);
               trace[15*12+i]=mju_norm3(vel);
           }
        }
        if(k>=0 && k%stride==0)copy''')
    change('if(limit){\n            // Project','if(limit && k>=0){\n            // Project')
    change('log_contact(clock);','log_contact(clock);log_contact(k<0 ? 11:12);')
    change('if(dwell[i]*m->opt.timestep>stats[7+2*n]){','''int idxPhase=(k<0?13:14)*12;
            trace[idxPhase]=max(trace[idxPhase],(k<0?dwell[i]:min(dwell[i],k+1))*dt);
            if(dwell[i]*m->opt.timestep>stats[7+2*n]){''')
    cpp=ROOT/'settle_270101_1309.cpp';binary=cpp.with_suffix('.dylib')
    cpp.write_text(code)
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(cpp),
            str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(binary)],check=True)
    a=ct.CDLL(str(binary));f=a.simulate;f.argtypes=broad.wide.argtypes;f.restype=ct.c_int
    a.connect_trace.argtypes=[ct.c_void_p];a.connect_trace.restype=None
    broad.wide=f
    return a
telemetry=build_settle()
# First frame in the active clock now contains the settled pile. Check initial coordinates in the pre-roll instead.
src=textwrap.dedent(inspect.getsource(broad.Log.motion))
line='assert np.array_equal(x[0,-s.n*7:],self.start.ravel())'
assert src.count(line)==1
scope=vars(broad).copy()
exec(src.replace(line,'assert np.array_equal(self.trace.ravel()[192:192+s.n*7],self.start.ravel())'),scope)
class Gentle(Inspect):motion=scope['motion']
def launch(ref):
    i=int(ref['case']);us=float(ref['us']);rep=int(ref['rep']);s=fixture(i,'pile',rep,us,globals()[ref['hardware']]);assert s.n==5
    tr=Gentle(s,i,'pile',rep,us,1,ref['offset'])
    z=tr.trace=np.zeros((22,12))
    telemetry.connect_trace(z.ctypes.data)
    y=tr.inspect(debounce)
    x,st,ev,report=tr.arrays
    assert np.all(report[23:38:3]>=0) and y['pose']==ref['pose'] and y['seed']==int(ref['seed'])
    assert abs(st[0]-max(z[11,0],z[12,0]))<1e-8
    assert y['overlap_flag']==bool(z[11,9] or z[12,9])
    q={k:ref[k] for k in 'panel case shape load rep us seed pose hardware insert'.split()}
    for k in 'outcome overlap_flag pinch_flag max_overlap_mm opposing_ms lower early strict_broad one turn success solver_code inhibit'.split():
        q['original_'+k]=ref[k];q['settle_'+k]=y[k]
    q.update(before_mm=round(z[11,0],6),after_mm=round(z[12,0],6),before_hit=bool(z[11,9]),after_hit=bool(z[12,9]),
        before_pinch_ms=round(z[13,0]*1000,5),after_pinch_ms=round(z[14,0]*1000,5),peak_parts=pair(s,z[0]),
        peak_s=round(z[0,1],7),peak_pinch_end_s=round(z[1,1],7),max_speed_start_mm_s=round(max(z[15,:5]),4),
        center_y_start='|'.join(str(round(v,2)) for v in x[0,-35:].reshape(-1,7)[:,1]))
    return q
if __name__=='__main__':
    rows=[r for r in collect() if r['option']=='shared' and r['load']=='pile' and r['rep']=='0']
    assert len(rows)==72
    with open(ROOT/'settle_270101_1309.csv','x') as out,ThreadPoolExecutor(3) as pool:
        writer=None
        for j,r in enumerate(pool.map(launch,rows)):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(r));writer.writeheader()
            writer.writerow(r);out.flush()
            if not j%10:print(j,r['case'],r['before_mm'],r['after_mm'],flush=True)
