"""Run 58 designs x 4 loads x 24 starts. Atomic blocks with deterministic resume."""
import os
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
from plan_261231_1622 import *
import fcntl, hashlib, sqlite3, zlib, random, shutil, subprocess, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from dataclasses import asdict
from datetime import datetime
STAMP='261231_1625'
DB=HERE/f'runs_{STAMP}.sqlite'
META=HERE/f'manifest_{STAMP}.json'
CHECKOUT=HERE/'checkout_261231_1625.csv'
WORKERS=12
FLOOR=5*1024**3
EACH=len(LOADS)*BLOCK
NB=ROUNDS//BLOCK
def contract():
    lib=HERE.parent/'library'
    basis=[HERE/x for x in ('plan_261231_1622.py','fixture_261231_1615.py','hardware_261231_1614.json',
             'dynamics_261231_1612.cpp','cartridge_261231_1620.py',Path(__file__).name)]
    basis+=[HERE.parent/'build'/'flow_261231_1612.dylib']
    basis+=[lib/x for x in ('catalog_261231_1610.py','geometry_261231_1610.csv','bodies_261231_1610.npz',
             'cases_261231_1610.csv','escapement_261231_1616.csv','escapement_cases_261231_1616.csv','escapement_261231_1616.npz')]
    return json.loads(json.dumps(dict(cases=COUNT,designs={k:asdict(v) for k,v in CANDIDATES.items()},
             loads=LOADS,rounds=ROUNDS,block=BLOCK,total=TOTAL,timestep=DT,solver=mj.__version__,
             numpy=np.__version__,python=sys.version,fields=DTYPE.descr,events=EVENTS,causes=CAUSE,
             sha256={str(p.relative_to(HERE.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in basis})))

def freeze():
    state=contract()
    if META.exists():
        if state!=json.loads(META.read_text()):raise RuntimeError('Study sources or versions changed. Create a new study.')
    else:
        if DB.exists():raise RuntimeError('Manifest missing')
        with META.open('x')as f:json.dump(state,f,indent=2)

def key(c,d,b):
    return (b*COUNT+c)*len(NAMES)+d
def unpack(idx):
    u,d=divmod(idx,len(NAMES));b,c=divmod(u,COUNT)
    return c,d,b
def blocks(done):
    # First block for all cases before the second pass. Provide diverse live examples first.
    lib=catalog()
    for b in range(NB):
        rng=random.Random(35622+b)
        cases=list(range(COUNT))
        rng.shuffle(cases)
        if b==0:
            priority=[12519,2074,3661,12505,12511,10453,5061]
            cases.sort(key=lambda c:priority.index(c) if c in priority else 7 if lib.cases[c]['named'] else 8 if lib.cases[c]['selected'] else 9)
        for c in cases:
            order=list(range(len(NAMES)))
            rng.shuffle(order)
            if b==0 and c==12519:
                h=NAMES.index('line-wing');order.remove(h);order.insert(0,h)
            for d in order:
                i=key(c,d,b)
                if not done[i]:yield i

def simulate(idx):
    c,d,b=unpack(idx)
    out=np.zeros((len(LOADS),BLOCK),DTYPE)
    for j,load in enumerate(LOADS):
        s=setup(c,NAMES[d],load,b*BLOCK)
        for rr in range(BLOCK):
            rng=seed(c,load,b*BLOCK+rr)
            code,x,stats=s.motion(rng,load)
            if not len(x) or stats[5]>1e-5:raise ValueError(('verify start',c,d,b,j,rr,stats))
            out[j,rr]=score(s,code,x,stats)
    return zlib.compress(out.tobytes(),3)

def inflate(blob):
    x=np.frombuffer(zlib.decompress(blob),dtype=DTYPE)
    return x.reshape(len(LOADS),BLOCK)

def read():
    return sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=15)

def single(db,c,d,load,rep):
    row=db.execute('select data from shots where id=?',(key(c,d,rep//BLOCK),)).fetchone()
    return None if not row else inflate(row[0])[LOADS.index(load),rep%BLOCK]

def counts(x):
    hit=(x['events'][:,:,None]>>np.arange(len(EVENTS)))&1
    causes=x['cause'][:,:,None]==np.arange(len(CAUSE))
    return np.concatenate((hit.sum(1),causes.sum(1)),axis=1)

def initialize(db):
    db.executescript('''PRAGMA journal_mode=WAL;
    PRAGMA synchronous=NORMAL;
    CREATE TABLE IF NOT EXISTS shots(id INTEGER PRIMARY KEY,data BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS totals(d INTEGER PRIMARY KEY,data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS heartbeat(id INTEGER PRIMARY KEY, state TEXT, trials INTEGER, started REAL, updated REAL, speed REAL, workers INTEGER);''')
    done=bytearray(TOTAL//EACH)
    for i, in db.execute('select id from shots'):done[i]=1
    tallies=np.zeros((len(NAMES),len(LOADS),len(EVENTS)+len(CAUSE)),dtype=np.int64)
    for d,x in db.execute('select d,data from totals'):tallies[d]=json.loads(x)
    trials=sum(done)*EACH
    if int(tallies[:,:,len(EVENTS):].sum())!=trials:raise ValueError('Accounting mismatch')
    return done,tallies,trials
def update(db,state,n,start,base):
    now=time.time()
    db.execute('insert or replace into heartbeat values(1,?,?,?,?,?,?)',(state,n,start,now,(n-base)/max(1,now-start),WORKERS))
    db.commit()

def powered():
    return b'AC Power' in subprocess.check_output(['/usr/bin/pmset','-g','batt']).splitlines()[0]
def main():
    lock=open(HERE/f'job_{STAMP}.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    os.nice(9)
    freeze()
    db=sqlite3.connect(DB,timeout=60)
    done,tallies,n=initialize(db)
    base=n;start=time.time();last=0;wake=None
    update(db,'starting',n,start,base)
    print(datetime.now(),'start',n,TOTAL,flush=True)
    jobs=blocks(done)
    pending={}
    try:
        with ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context('spawn'))as pool:
            while n<TOTAL:
                if time.time()-last>45:
                    free=shutil.disk_usage(HERE).free
                    while free<FLOOR:
                        if wake:wake.terminate();wake=None
                        update(db,'paused for disk space',n,start,base)
                        time.sleep(180)
                        free=shutil.disk_usage(HERE).free
                    if powered():
                        if not wake or wake.poll()!=None:
                            wake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
                    elif wake:
                        wake.terminate();wake=None
                    print(datetime.now(),'saved',n,'rate',round((n-base)/max(1,time.time()-start),2),'free_gib',round(free/2**30,2),flush=True)
                    last=time.time()
                while len(pending)<WORKERS*2:
                    idx=next(jobs,None)
                    if idx is None:break
                    pending[pool.submit(simulate,idx)]=idx
                if not pending:raise RuntimeError('Queue unexpectedly empty')
                ready,_=wait(pending,timeout=20,return_when=FIRST_COMPLETED)
                for f in ready:
                    idx=pending.pop(f);d=idx%len(NAMES)
                    blob=f.result()
                    tallies[d]+=counts(inflate(blob))
                    db.execute('insert into shots values(?,?)',(idx,blob))
                    db.execute('insert or replace into totals values(?,?)',(d,json.dumps(tallies[d].tolist())))
                    n+=EACH
                update(db,'running',n,start,base)
        assert n==TOTAL and db.execute('select count(*) from shots').fetchone()[0]*EACH==TOTAL
        assert np.all(tallies[:,:,len(EVENTS):].sum(2)==COUNT*ROUNDS)
        update(db,'complete',n,start,base)
        print(datetime.now(),'complete',n,flush=True)
    except BaseException:
        db.rollback()
        update(db,'interrupted',db.execute('select count(*) from shots').fetchone()[0]*EACH,start,base)
        raise
    finally:
        if wake:wake.terminate()
        db.close()
if __name__=='__main__':main()
