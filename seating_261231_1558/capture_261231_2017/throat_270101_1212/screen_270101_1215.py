"""Compare the same feed poses. Record underhang and radial occupancy before rotation."""
import csv,gzip,hashlib,time,itertools
from concurrent.futures import ThreadPoolExecutor
from spacer_270101_1212 import *
PANEL=[2074,12519,3661,12541,12505,9013,12564,12332,12567,12524,12589,6378,1201,7962,238,9818,12717,12725,12741,12749,12757,12769,473,12506,12504]
def size(i):return float(lib.cases[i]['length_mm'])
def active(i):return 24.75-size(i)-1.20>=4.
def diagnose(s,tr):
    n=s.n
    q=tr[:161,-7*n:].reshape(-1,n,7)
    angle=tr[:,s.model.joint('drum').qposadr[0]]
    peak=occ=stack=under=pair=0
    extra=0.
    for k in range(72,161):
        if abs(angle[k])>math.radians(1):continue
        vs=[]
        for j,t in enumerate(q[k]):
            if not(12.8<t[2]<22.9 and abs(t[1])<12.5 and abs(t[0])<5.):continue
            v=s.vs[j]@rotation(t[3:]).T+t[:3]
            lo=v.min(0);hi=v.max(0)
            if lo[2]<12.8 or hi[2]>22.85 or lo[1]<-12.425 or hi[1]>12.425 or np.max(np.abs(v[:,0]))>4.87:continue
            extra=max(extra,hi[1]-s.face)
            if hi[1]>s.face+.20:under=1
            if np.max(v[:,0]**2+v[:,2]**2)<=22.05**2:vs.append((lo,hi))
        peak=max(peak,len(vs))
        if k==160:occ=len(vs)
        for (a,b),(c,d) in itertools.combinations(vs,2):
            overlap=np.minimum(b,d)-np.maximum(a,c)
            if max(b[1],d[1])>s.face+.2:pair=1
            if overlap[1]>.2 and overlap[0]>.2 and overlap[2]<=.05:stack=1
    return [under,round(extra,3),peak,occ,pair,stack]
DIAGS=['beyond','beyond_mm','peak_count','at_turn','pair_beyond','stack']
def trial(args,build=make,arms=('stock','spacer')):
    i,l,r,us=args
    origin=None;out=[]
    for arm in arms if active(i) else ('stock',):
        s=build(i,l,arm,us)
        key=seed(i,l,r)
        start=s.launch(key,l)
        if origin is None:origin=start
        assert np.array_equal(origin,start)
        code,tr,st=s.motion(key,l)
        assert np.array_equal(tr[0,-s.n*7:].reshape(-1,7),start)
        rec=decode(score(s,code,tr,st))
        data=diagnose(s,tr) if rec['outcome']!='numerical' else ['']*len(DIAGS)
        out.append(dict(case=i,shape=lib.cases[i]['shape'],name=lib.cases[i]['label'],arm=arm,load=l,rep=r,us=us,
                   seed=key,pose=hashlib.sha256(start.tobytes()).hexdigest()[:16],paired=active(i),
                   length_mm=round(size(i),4),block_mm=round(s.space,4),**dict(zip(DIAGS,data)),**rec))
    return out
def batch(jobs,name,worker=trial,threads=6):
    t=time.time()
    with gzip.open(home/name,'xt')as f,ThreadPoolExecutor(threads)as pool:
        for k,rows in enumerate(pool.map(worker,jobs)):
            if k==0:
                w=csv.DictWriter(f,fieldnames=list(rows[0]))
                w.writeheader()
            w.writerows(rows)
            if (k+1)%10==0 or k==len(jobs)-1:
                f.flush()
                print(name,k+1,len(jobs),round(time.time()-t,1),flush=True)
if __name__=='__main__':
    for us in [125,62.5]:
        batch([(i,l,r,us)for l in ('pile','last2','solo')for i in PANEL for r in range(4)],
             f'paired_{int(us*10)}_270101_1215.csv.gz')
