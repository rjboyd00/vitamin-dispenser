"""Archive complete handoff states immediately before the first active controller tick."""
from settle_270101_1309 import *
def setup():
    src=(ROOT/'settle_270101_1309.cpp').read_text()
    hook='for(int k=-pre;k<=steps;++k){'
    assert src.count(hook)==1
    src=src.replace(hook,hook+'''
      if(k==0){
        mj_getState(m,d,trace+264,mjSTATE_INTEGRATION);
        for(int i=0;i<n;i++)trace[230+i]=dwell[i];
      }''')
    cpp=ROOT/'snapshots_270101_1312.cpp';binary=cpp.with_suffix('.dylib')
    cpp.write_text(src)
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(cpp),str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(binary)],check=True)
    a=ct.CDLL(str(binary));f=a.simulate;f.argtypes=broad.wide.argtypes;f.restype=ct.c_int
    a.connect_trace.argtypes=[ct.c_void_p];a.connect_trace.restype=None
    def stop(m,d,n,steps,*args):return f(m,d,n,0,*args)
    broad.wide=stop;scope["wide"]=stop
    return a
get=setup()
refs={r['seed']:r for r in csv.DictReader(open(ROOT/'settle_270101_1309.csv'))}
def record(r):
    i=int(r['case']);us=float(r['us']);s=fixture(i,'pile',0,us,globals()[r['hardware']])
    tr=Gentle(s,i,'pile',0,us,1,r['offset'])
    spec=mj.mjtState.mjSTATE_INTEGRATION
    size=mj.mj_stateSize(s.model,spec)
    a=tr.trace=np.zeros(264+size)
    get.connect_trace(a.ctypes.data)
    assert tr.motion(debounce)==0
    x,st,ev,report=tr.arrays
    ref=refs[r['seed']]
    assert round(st[0],6)==float(ref['before_mm']) and round(1000*st[-3],5)==float(ref['before_pinch_ms'])
    state=a[264:];d=mj.MjData(s.model)
    mj.mj_setState(s.model,d,state,spec)
    assert np.array_equal(d.qpos[-35:],x[0,-35:]) and abs(d.time-.5)<1e-9
    assert round(max(np.linalg.norm(d.qvel[-30:].reshape(5,6)[:,:3],axis=1)),4)==float(ref['max_speed_start_mm_s'])
    return {k:r[k] for k in 'panel seed case pose us hardware insert'.split()}|dict(size=size,digest=hashlib.sha256(state.tobytes()).hexdigest()),state,st,a[230:235],tr.start
if __name__=='__main__':
    datasets={}
    with ThreadPoolExecutor(3)as pool,open(ROOT/'states_270101_1312.csv','x')as out:
        writer=None
        for meta,state,st,dwell,launch in pool.map(record,[r for r in collect() if r['option']=='shared' and r['seed']in refs]):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(meta));writer.writeheader()
            writer.writerow(meta)
            for key,data in [('state',state),('stats',st),('dwell',dwell),('launch',launch)]:datasets[key+'_'+meta['seed']]=data
    assert len(datasets)==288
    np.savez_compressed(ROOT/'states_270101_1312.npz',**datasets)
