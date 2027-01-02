"""Match the upper mechanism, sensor draws, and one request including an outlet monitor."""
from drive_270101_1604 import *
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()[:20]
def evaluate(q):
    code=q.motion(q.opt.control())
    s=q.s;m=s.model;n=s.n;opt=q.option
    x,st,ev,v=q.arrays
    o=q.data[156:]
    assert np.isfinite(q.data).all() and np.isfinite(x).all()
    j=int(v[3]);command=j>=0 and len(x)>j and ev[j,6]>0
    times=v[23:23+3*n].reshape(-1,3)
    passed=np.where(times[:,0]>0)[0]
    delivery=None;angle='';triggered=[];free=True;t0=j*.01
    if command:
        xy=x[j,-7*n:].reshape(n,7)
        for k,p in enumerate(xy):
            R=np.zeros(9);mj.mju_quat2Mat(R,p[3:]);R=R.reshape(3,3)
            h=(s.vs[k]@R.T+p[:3])
            if abs(p[0])<4.875 and -12.375<p[1]<s.face and 16.8<=p[2]<22.85:
                triggered.append(k)
                # Broad face flatness from the model's local thickness axis.
                angle=np.degrees(np.arccos(np.clip(abs(R[2,1]),0.,1.)))
            elif np.any((abs(h[:,0])<=4.88)&(h[:,1]>-12.375)&(h[:,1]<12.375)&(h[:,2]<22.6)):
                free=False
    if len(passed):
        k=passed[np.argmin(times[passed,0])];t,xx,yy=times[k]
        delivery=float(t)
    only=bool(code==0 and command and len(passed)==1 and t0<delivery<=t0+1. and abs(xx)<24 and -15.2<yy<20)
    same=bool(only and triggered==[int(k)])
    pulse=bool(command and not o[10] and o[7]==1 and o[9]>=40)
    trip=bool(v[75])
    if opt.ms:arrived=bool(command and o[1]>16.235 and o[0]>0 and abs(x[-1,4])<.12)
    else:arrived=bool(command and abs(x[-1,4]-np.pi)<np.radians(2.))
    alert=bool(st[0]>.25 or st[7+2*n]>=.010)
    true_gate=bool(command and v[8]==0 and v[9]<=3.5)
    carried=bool(same and free and pulse and arrived and true_gate and not trip and not alert)
    # Operational model alerts and geometry are scored offline. They do not feed back into release.
    evs=q.data[188:188+9200].astype(np.uint16)
    frames=np.flatnonzero(evs)
    wave=' '.join(str(i)+'.'+str(evs[i])for i in frames)
    slip=q.data[10*13+9];peak=q.data[10*13]
    return dict(**q.meta,arm=opt.name,launch=digest(q.start),signals=digest(q.errors),out_y=q.align[0],out_z=q.align[1],
        code=code,detected=int(v[1])>=0,retries=int(v[2]),command=command,tick=j,pocket=len(triggered),
        ids='|'.join(map(str,triggered)),angle_deg=angle,free=free,true_gate=true_gate,
        pre=digest(x[:j if command else len(x),-7*n:]),trip=trip,end=len(x)-1,actual=x[-1,4],
        holes=len(passed),exit_s=delivery,exit_x=(xx if delivery else ''),exit_y=(yy if delivery else ''),
        delay_s=(delivery-t0 if command and delivery else ''),exit_speed=v[85],one=only,identity=same,
        pulse=pulse,monitor_fault=int(o[10]),shadow_count=int(o[7]),dark_ms=o[8]*.5,wave=wave,
        interlock=pulse and arrived and not trip,motor=arrived,screen=carried,flat=bool(carried and angle<=3),
        pinch=bool(st[7+2*n]>=.01),opposed_ms=st[7+2*n]*1e3,overlap=bool(st[0]>.25),depth_mm=st[0],
        upstream_peak_N=max(q.data[13*k]for k in (1,2,3,4,5)),peak_N=peak,slip_mJ=slip,
        release_N=o[11],release_time=o[12],release_zone=int(o[13]),release_Ns=o[14],release_depth=o[15],
        release_slip=o[16],return_N=o[17],plate_max_mm=o[1],plate_error_mm=o[2],plate_mm_s=o[3],
        effort_N=o[4],limit_ms=o[5]*1000,return_at=o[0],jaw_peak_N=q.data[78],stair_slow_s=v[15])
def paired(job,arms=options,off=583000000):
    result=[evaluate(Paired(job,o,off))for o in arms]
    assert all(len({r[k]for r in result})==1 for k in ('signals','launch','out_y','out_z','seed','pose'))
    a,b=result[-2:]
    assert (a['pre'],a['tick'],a['detected'])==(b['pre'],b['tick'],b['detected']),job
    return result
if __name__=='__main__':
    stage=sys.argv[1]
    count,step={'screen':([0],62.5),'repeat':([1,2],62.5),'fine':([0],31.25)}[stage]
    jobs=plans(group17,count,step);np.random.default_rng(15881).shuffle(jobs)
    run_batch(jobs,CELL/(stage+'_270101_1605.csv.gz'),paired,8)

