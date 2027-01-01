"""Analyze a completed mesh campaign only. Use --self-test for a synthetic database.
The default reports readiness. --run writes summaries. --case N prints per-arm CSV.
No simulator entry point, write connection to campaign data, or checkout inputs are used.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, json, math, shutil, sqlite3, sys, tempfile, zlib
from contextlib import closing
from datetime import datetime
from pathlib import Path
from statistics import NormalDist
import campaign_261231_1625 as campaign
import numpy as np

ROOT=Path(__file__).resolve().parent
BASE={'hopper':'hopper-wing','stairs':'stairs-stock','drum':'drum-stock-spring','line':'line-wing'}
LOADS=campaign.LOADS
EVENTS=campaign.EVENTS
CAUSES=campaign.CAUSE
COLUMNS=EVENTS+['cause_'+k for k in CAUSES]+['bodies_passing','aligned_bodies','exits']
ROUNDS=campaign.ROUNDS
BLOCK=campaign.BLOCK
HALF=ROUNDS//2
PHASES=['discovery','replication','all']
CHUNK=64
REPS=2000
RNG_SEED=2612311631
Z=NormalDist().inv_cdf(.975)
RESERVE=64*1024**2
assert ROUNDS==24 and ROUNDS%BLOCK==0

def wilson(k,n):
    p=k/n
    m=1+Z*Z/n
    h=Z*math.sqrt(p*(1-p)/n+Z**2/(4*n*n))
    a=p+Z*Z/(2*n)
    return (max(0.,(a-h)/m),min(1.,(a+h)/m))

HALF_INTERVALS=[tuple(round(v,8) for v in wilson(k,HALF)) for k in range(HALF+1)]

def check_disk(directory,margin=RESERVE):
    if shutil.disk_usage(directory).free < campaign.FLOOR+margin:
        raise RuntimeError('Insufficient space above the campaign 5 GiB reserve.')

def save_rows(path,rows):
    rows=iter(rows)
    first=next(rows)
    with path.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(first))
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)

def filehash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def phase_counts(x):
    """The last axis has the 24 matched rounds, in schedule order."""
    return x.reshape(*x.shape[:-1],2,HALF).sum(axis=-1,dtype=np.uint16)

def votes(x):
    """All masks include numerical faults in the denominator as unresolved nonpasses."""
    return (x['cause']==CAUSES.index('pass'),
            x['events'] & (1<<EVENTS.index('double')) != 0,
            x['cause']==CAUSES.index('numerical'))

def differences(x,y):
    return ''.join(np.array(['-','=','+'])[x.astype(np.int8)-y.astype(np.int8)+1])

def counts_text(x):
    return ''.join(np.where(x,'1','0'))

def check_complete(db,expected):
    heartbeat=db.execute('SELECT state,trials FROM heartbeat WHERE id=1').fetchone()
    if not heartbeat or tuple(heartbeat)!=('complete',expected):
        state,n=heartbeat if heartbeat else ('no heartbeat',0)
        raise RuntimeError(f'Waiting for all matched starts. State {state}, {n:,}/{expected:,} saved. No comparisons produced.')
    n,lo,hi=db.execute('SELECT count(*),min(id),max(id) FROM shots').fetchone()
    if n*len(LOADS)*BLOCK!=expected or lo!=0 or hi!=n-1:
        raise ValueError('Completed heartbeat but missing or out-of-range shot keys.')

class Analysis:
    def __init__(self,db,cases,names):
        self.db,self.cases,self.names=db,cases,list(names)
        self.n,self.d,self.l=len(cases),len(names),len(LOADS)
        self.expected=self.n*self.d*self.l*ROUNDS
        check_complete(db,self.expected)
        if [r['case_id'] for r in cases]!=list(range(self.n)):raise ValueError('Case index mismatch')
        _,self.gid,self.masscount=np.unique([r['id'] for r in cases],return_inverse=True,return_counts=True)
        self.ng=len(self.masscount)
        if self.masscount.max()*HALF*5>255:raise ValueError('Mass multiplicity exceeds the compact counter capacity')
        self.modules=[campaign.CANDIDATES[k].module for k in self.names]
        self.groups={}
        for module,baseline in BASE.items():
            options=[i for i,m in enumerate(self.modules) if m==module]
            if not options:continue
            self.groups[module]=sorted(options,key=lambda j:(self.names[j]!=baseline,self.names[j]))
            if self.names[self.groups[module][0]]!=baseline:raise ValueError('Missing module baseline')
        self.labels=self.names+['nominated-'+m for m in self.groups]
        self.module_for=self.modules+list(self.groups)
        self.ref=np.array([self.groups[m][0] for m in self.module_for])
        self.a=len(self.labels)

    def fetch(self,start,end):
        """Sequential index ranges across six blocks. No sorting or temporary tables in SQLite."""
        n=end-start
        x=np.empty((n,self.d,self.l,ROUNDS),dtype=campaign.DTYPE)
        for block in range(ROUNDS//BLOCK):
            first=(block*self.n+start)*self.d
            stop=first+n*self.d
            buf=np.empty((n*self.d,self.l,BLOCK),dtype=campaign.DTYPE)
            seen=0
            for key,blob in self.db.execute('SELECT id,data FROM shots WHERE id>=? AND id<? ORDER BY id',(first,stop)):
                if key!=first+seen:raise ValueError('Shot key out of sequence')
                buf[seen]=campaign.inflate(blob)
                seen+=1
            if seen!=len(buf):raise ValueError('Shot block truncated')
            x[...,block*BLOCK:(block+1)*BLOCK]=buf.reshape(n,self.d,self.l,BLOCK)
        if (x['cause']>=len(CAUSES)).any() or (x['events']>>len(EVENTS)).any():
            raise ValueError('Unrecognized endpoint encoding')
        ok,doub,num=votes(x)
        if not np.array_equal(ok,(x['events']>>EVENTS.index('success'))&1) or not np.array_equal(num,x['code']!=0):
            raise ValueError('Success or numerical status does not agree with the encoded cause')
        if not np.array_equal(doub,x['nexit']>1):raise ValueError('Exit multiplicity disagrees with event mask')
        return x

    def nominate(self,x):
        # Lexicographic priorities. Sorting BASE first and then by name resolves exact ties.
        ok,doub,num=votes(x[...,:HALF])
        p,d,u=(v.sum(axis=-1,dtype=np.int32) for v in (ok,doub,num))
        penalty=((HALF-p)*(HALF+1)+d)*(HALF+1)+u
        return np.stack([np.take(g,penalty[:,g,:].argmin(axis=1)) for g in self.groups.values()],axis=1)

    def case_rows(self,case,which=None,load=None):
        if not 0<=case<self.n:raise ValueError('Unknown case ID')
        x=self.fetch(case,case+1)
        picks=self.nominate(x)[0]
        ok,doub,num=[q[0] for q in votes(x)]
        for m,(mod,arms) in enumerate(self.groups.items()):
            if which and which!=mod:continue
            base=arms[0]
            for j,mode in enumerate(LOADS):
                if load and mode!=load:continue
                for d in arms:
                    for phase,k in zip(PHASES,[slice(0,HALF),slice(HALF,None),slice(None)]):
                        a,b=ok[d,j,k],ok[base,j,k]
                        n=len(a);v=int(a.sum());lo,hi=wilson(v,n)
                        yield dict(case_id=case,id=self.cases[case]['id'],mass_g=self.cases[case]['mass_g'],
                            module=mod,load=mode,design=self.names[d],baseline=self.names[base],nominated=int(picks[m,j]==d),
                            split=phase,n=n,passed=v,rate=v/n,wilson_low=lo,wilson_high=hi,baseline_passes=int(b.sum()),
                            difference_pp=100*(v-int(b.sum()))/n,gained=int((a&~b).sum()),lost=int((b&~a).sum()),
                            pass_bits=counts_text(a),baseline_bits=counts_text(b),paired_rounds=differences(a,b),
                            doubles=int(doub[d,j,k].sum()),numerical=int(num[d,j,k].sum()),
                            numerical_bits=counts_text(num[d,j,k]),baseline_numerical_bits=counts_text(num[base,j,k]),
                            **{event:int(np.count_nonzero(x['events'][0,d,j,k]&(1<<i))) for i,event in enumerate(EVENTS) if event!='success'})

    def _nominations(self,writer,x,picks,start):
        ok,doub,num=votes(x)
        for i,matched in enumerate(picks):
            c=self.cases[start+i]
            for m,(module,arms) in enumerate(self.groups.items()):
                b=arms[0]
                for j,load in enumerate(LOADS):
                    d=matched[m,j]
                    a,ref=ok[i,d,j],ok[i,b,j]
                    row=[c['case_id'],c['id'],c['mass_g'],module,load,self.names[d],self.names[b]]
                    for segment in [slice(0,HALF),slice(HALF,None)]:
                        u,v=a[segment],ref[segment]
                        na,nb=int(u.sum()),int(v.sum())
                        row.extend([len(u),na,nb,na-nb,round(100*(na-nb)/len(u),6),
                                    int((u&~v).sum()),int((v&~u).sum()),int(doub[i,d,j,segment].sum()),
                                    int(num[i,d,j,segment].sum()),int(num[i,b,j,segment].sum()),
                                    *HALF_INTERVALS[na],*HALF_INTERVALS[nb]])
                    writer.writerow(row+[counts_text(a),counts_text(ref),differences(a,ref),
                                         counts_text(num[i,d,j]),counts_text(num[i,b,j])])

    def aggregate(self,out):
        # Compact totals by geometry prevent an alternate mass from receiving a second vote.
        # Axis order metric, geometry, arm, load, 12-round split. No 70-million-row extract.
        cube=np.zeros((len(COLUMNS),self.ng,self.a,self.l,2),dtype=np.uint8)
        tallies=np.zeros((self.d,self.l,len(EVENTS)+len(CAUSES)),np.int64)
        parts=['n','pass','baseline_pass','net','difference_pp','gained','lost','double','numerical',
               'baseline_numerical','wilson_low','wilson_high','baseline_wilson_low','baseline_wilson_high']
        with gzip.open(out,'xt',compresslevel=3,newline='',encoding='utf-8') as f:
            w=csv.writer(f)
            w.writerow(['case_id','id','mass_g','module','load','nominated','baseline']+
                       [phase+'_'+k for phase in PHASES[:2] for k in parts]+
                       ['pass_bits','baseline_bits','paired_rounds','numerical_bits','baseline_numerical_bits'])
            for start in range(0,self.n,CHUNK):
                if start%(CHUNK*16)==0:check_disk(out.parent)
                end=min(start+CHUNK,self.n)
                x=self.fetch(start,end)
                picks=self.nominate(x)
                self._nominations(w,x,picks,start)
                chosen=x[np.arange(end-start)[:,None,None],picks,np.arange(self.l)[None,None,:]]
                x=np.concatenate([x,chosen],axis=1)
                e=x['events'].copy();cause=x['cause'].copy()
                gids=self.gid[start:end]
                unique=len(np.unique(gids))==len(gids)
                def collect(j,masks):
                    cnt=phase_counts(masks)
                    if j<tallies.shape[2]:
                        tallies[:,:,j]+=cnt[:,:self.d].sum(axis=(0,3),dtype=np.int64)
                    if unique:
                        cube[j,gids]+=cnt.astype(np.uint8)
                    else:
                        np.add.at(cube[j],gids,cnt.astype(np.uint8))
                for j in range(len(EVENTS)):collect(j,(e>>j)&1)
                for j in range(len(CAUSES)):collect(len(EVENTS)+j,cause==j)
                for j,k in enumerate(['passed','aligned','nexit']):collect(tallies.shape[2]+j,x[k])
                if end==self.n or end%(CHUNK*16)==0:print('Cases checked',end,'of',self.n,file=sys.stderr,flush=True)
        saved=self.db.execute('SELECT d,data FROM totals ORDER BY d').fetchall()
        if [i for i,v in saved]!=list(range(self.d)) or not np.array_equal(tallies,np.asarray([json.loads(v)for i,v in saved])):
            raise ValueError('Administrative totals do not reproduce from all shot blocks')
        return cube

    def weights(self,replicates):
        """One draw of whole shapes per replicate, shared across all arms, loads, and splits."""
        rng=np.random.default_rng(RNG_SEED)
        w=np.empty((replicates,self.ng),dtype=np.float32)
        for k in range(replicates):
            w[k]=np.bincount(rng.integers(self.ng,size=self.ng),minlength=self.ng)
        return w

    def pooled(self,cube,reps):
        w=self.weights(reps)
        def compute(j):
            data=cube[j].astype(np.float32)/self.masscount[:,None,None,None].astype(np.float32)
            # Integrate both masses of a shape first. Multiplication sums paired start counts.
            obs=data.sum(axis=0,dtype=np.float64)
            flat=data.reshape(self.ng,-1)
            used=np.flatnonzero(flat.max(axis=0))
            sampled=np.zeros((reps,flat.shape[1]),dtype=np.float32)
            if len(used):sampled[:,used]=w@np.ascontiguousarray(flat[:,used])
            return obs,sampled.reshape(reps,self.a,self.l,2)
        for name in COLUMNS+['restart_given_stop','resumed_given_pause']:
            if name in ('restart_given_stop','resumed_given_pause'):
                den,num=('stopped','restarted') if name=='restart_given_stop' else ('motor_pause','motor_resumed')
                deni=COLUMNS.index(den)
                basehat,basesample=compute(deni)
            else:
                num=name
                deni=None
            j=COLUMNS.index(num)
            rate,sample=compute(j)
            for p,phase in enumerate(PHASES):
                part=lambda a:a[...,p] if p<2 else a.sum(axis=-1)
                n=HALF if p<2 else ROUNDS
                denom=part(basehat) if deni is not None else self.ng*n
                bootden=part(basesample) if deni is not None else self.ng*n
                with np.errstate(divide='ignore',invalid='ignore'):
                    level=part(rate)/denom
                    means=part(sample)/bootden
                source=part(cube[j]).sum(axis=0,dtype=np.int64)
                starts=part(cube[deni]).sum(axis=0,dtype=np.int64) if deni is not None else np.full(source.shape,self.n*n)
                diff=level-level[self.ref,:]
                paired=means-means[:,self.ref,:]
                def limits(a):
                    flat=a.reshape(reps,-1)
                    have=np.isfinite(flat).any(axis=0)
                    ci=np.full((2,flat.shape[1]),np.nan)
                    if have.any():
                        selected=flat[:,have]
                        quantile=np.quantile if np.isfinite(selected).all() else np.nanquantile
                        ci[:,have]=quantile(selected,[.025,.975],axis=0)
                    return ci.reshape(2,self.a,self.l)
                ci,pci=limits(means),limits(paired)
                usable=np.isfinite(paired).sum(axis=0)
                for a,arm in enumerate(self.labels):
                    for l,load in enumerate(LOADS):
                        def clean(y):return round(float(y),9) if np.isfinite(y) else ''
                        yield dict(module=self.module_for[a],design=arm,load=load,split=phase,metric=name,
                            baseline=self.names[self.ref[a]],cases=self.n,geometries=self.ng,rounds=n,
                            raw_count=int(source[a,l]),raw_denominator=int(starts[a,l]),estimate=clean(level[a,l]),
                            low95=clean(ci[0,a,l]),high95=clean(ci[1,a,l]),difference=clean(diff[a,l]),
                            difference_low95=clean(pci[0,a,l]),difference_high95=clean(pci[1,a,l]),
                            paired_replicates=int(usable[a,l]))

    def publish(self,parent,reps=REPS,synthetic=False):
        check_disk(parent)
        stamp=datetime.now().strftime('%y%m%d_%H%M')
        dest=parent/f'flow_analysis_{stamp}'
        if dest.exists():raise FileExistsError(dest)
        with tempfile.TemporaryDirectory(dir=parent,prefix='.matched-') as tmp:
            stage=Path(tmp)/dest.name
            stage.mkdir()
            nominations=stage/f'nominations_{stamp}.csv.gz'
            cube=self.aggregate(nominations)
            check_disk(parent)
            pooled=stage/f'pooled_{stamp}.csv'
            save_rows(pooled,self.pooled(cube,reps))
            with pooled.open(newline='') as f:
                passed=[r for r in csv.DictReader(f) if r['metric']=='success']
            assert len(passed)==len(PHASES)*self.a*self.l
            summary=stage/f'success_{stamp}.csv'
            save_rows(summary,passed)
            check_disk(parent)
            cfg=dict(synthetic=synthetic,starts=self.expected,geometries=self.ng,cases=self.n,arms=self.names,
                     baselines=BASE,rounds=ROUNDS,bootstrap_geometry_draws=reps,seed=RNG_SEED,
                     script_sha256=filehash(Path(__file__)),numpy=np.__version__,
                     manifest_sha256=None if synthetic else filehash(campaign.META),
                     protocol_sha256=None if synthetic else filehash(ROOT/'protocol_261231_1626.md'))
            (stage/f'methods_{stamp}.json').write_text(json.dumps(cfg,indent=2))
            guide=f"""# Matched mesh comparisons

The {self.expected:,} scheduled starts cover {self.n:,} shape and mass cases and {self.ng:,} geometries. Results are descriptive simulation estimates. A high rate in this catalog cannot establish reliability in a physical dispenser.

Open [{summary.name}]({summary.name}) for success. [All outcomes]({pooled.name}) includes the individual event flags, recorded failure category, body counts, and two conditional recovery rates. [Nominations]({nominations.name}) contains one row per case, module, and load. Each nominated row in the summary represents case-specific selections within one module, load, and split.

**Comparisons.** The baselines are {', '.join(BASE.values())}. The isolated drum reference uses the assembly’s stock terminal with spring supports. The discovery stage uses rounds 1–12. It selects the highest count of successes, then fewer doubles, fewer numerical stops, the baseline, and alphabetical name. Only rounds 13–24 provide an internal replication. The combined estimate for nominations reuses screening data.

**Weighting.** Each distinct geometry receives one vote. Within geometry, each assigned mass has equal weight. Raw counts and denominators retain individual cases. Rates are fractions and differences are candidate minus baseline. Multiply rate differences by 100 for percentage points. Bodies passing, aligned bodies, and exits are counts per start. Recovery is the ratio of geometry-weighted joint and qualifying counts. A missing conditional estimate means a zero denominator. Intervals are the 2.5th and 97.5th percentiles of {reps:,} whole-geometry resamples. Each draw retains all matched rounds, mass cases, arms, and loads. Paired conditional intervals omit draws missing either denominator. The paired_replicates field gives the retained count.

**Reading failure flags.** The cause columns give one category per shot according to the frozen scorer’s precedence. Multiple event flags may coexist. A numerical stop is unresolved and contributes no success. Some flags are unobservable after a stop. A zero flag on such a run cannot rule out the event. A stopped or restarted challenge is specific to the observation window in the protocol. These statistics do not establish physical damage, a motor specification, or a verified jam.

**Individual cases.** Use the same script with --case N and optionally --module line --load solo. This reads only the case’s matched blocks after the completed campaign gate. Each row includes a 95% Wilson interval and paired outcomes. Bits run from earliest to latest. In paired_rounds, + means a gain against baseline, - a loss, and = a tie. Read pass and numerical bit strings as text to preserve leading zeros. Nominations use 12 trials per split and discovery_net or replication_net is the signed success count difference. Even zero failures in 24 independent starts leaves a one-sided 95% upper failure bound of {100*(1-.05**(1/24)):.1f}% under a common binomial model. The catalog reflects modeled shapes and challenge layouts, with no market weighting or physical validation.
"""
            (stage/f'guide_{stamp}.md').write_text(guide,encoding='utf-8')
            if dest.exists():raise FileExistsError(dest)
            stage.rename(dest)
        return dest

def production(db):
    check_complete(db,campaign.TOTAL)
    if campaign.contract()!=json.loads(campaign.META.read_text()):
        raise ValueError('Frozen source, schema, or software contract mismatch')
    return Analysis(db,campaign.catalog().cases,campaign.NAMES)

def self_test():
    """Only the fixture below gets a write connection. No campaign database access."""
    names=['hopper-wing','hopper-rotate','hopper-funnel','stairs-stock','stairs-fast',
           'drum-stock-spring','drum-stock-bare','line-wing','line-funnel']
    cases=[dict(case_id=i,id=g,mass_g=.1*(1+i)) for i,g in enumerate([0,1,2,0])]
    s=(len(cases),len(names),len(LOADS),ROUNDS)
    shot=np.zeros(s,campaign.DTYPE)
    shot['cause']=CAUSES.index('empty')
    def event(index,name):shot['events'][index]|=1<<EVENTS.index(name)
    def passed(index):
        shot['cause'][index]=0
        event(index,'success')
    passed(np.s_[0,:,:,:])
    # Case 1 selects funnel alphabetically, then loses to the baseline on replication.
    passed(np.s_[1,1:3,:,:HALF]);passed(np.s_[1,0,:,HALF:])
    # Case 2 ranks a numerical stop ahead of a double, then selects the unflagged arm.
    event(np.s_[2,0,:,0],'double');shot['nexit'][2,0,:,0]=2
    shot['cause'][2,0,:,0]=CAUSES.index('multiple')
    shot['code'][2,1,:,0]=-3;shot['cause'][2,1,:,0]=CAUSES.index('numerical')
    event(np.s_[0,0,:,1],'stopped');event(np.s_[0,0,:,1],'restarted')
    # Case 3 prefers a numerical fault over a double when primary successes tie.
    for j in (0,2):
        event(np.s_[3,j,:,0],'double');shot['nexit'][3,j,:,0]=2
        shot['cause'][3,j,:,0]=CAUSES.index('multiple')
    shot['code'][3,1,:,0]=-2;shot['cause'][3,1,:,0]=CAUSES.index('numerical')
    with tempfile.TemporaryDirectory() as td:
        parent=Path(td)
        path=parent/'mini.sqlite'
        with closing(sqlite3.connect(path)) as db:
            db.executescript('CREATE TABLE shots(id INTEGER PRIMARY KEY,data BLOB);CREATE TABLE totals(d INTEGER PRIMARY KEY,data TEXT);CREATE TABLE heartbeat(id INTEGER PRIMARY KEY,state TEXT,trials INTEGER);')
            db.execute("INSERT INTO heartbeat VALUES(1,'running',0)")
            try:Analysis(db,cases,names)
            except RuntimeError:pass
            else:raise AssertionError('Incomplete fixture accepted')
            db.execute("UPDATE heartbeat SET state='complete',trials=?",(shot.size,))
            try:Analysis(db,cases,names)
            except ValueError:pass
            else:raise AssertionError('Missing keys accepted')
            counters=np.zeros((len(names),len(LOADS),len(EVENTS)+len(CAUSES)),np.int64)
            for block in range(ROUNDS//BLOCK):
                for i in range(len(cases)):
                    for j in range(len(names)):
                        a=shot[i,j,:,block*BLOCK:(block+1)*BLOCK]
                        ix=(block*len(cases)+i)*len(names)+j
                        db.execute('INSERT INTO shots VALUES(?,?)',(ix,zlib.compress(a.tobytes())))
                        counters[j]+=campaign.counts(a)
            for j,q in enumerate(counters):db.execute('INSERT INTO totals VALUES(?,?)',(j,json.dumps(q.tolist())))
            db.commit()
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            a=Analysis(db,cases,names)
            assert np.array_equal(a.fetch(1,4),shot[1:])
            assert np.array_equal(a.nominate(shot)[:,0,0],[0,2,2,1])
            local=list(a.case_rows(1,'hopper','solo'))
            r=next(r for r in local if r['design']=='hopper-funnel' and r['split']=='replication')
            assert r['paired_rounds']=='-'*HALF and r['lost']==12 and r['passed']==0
            assert r['nominated']==1 and abs(r['wilson_high']-.242494)<1e-5
            dest=a.publish(parent,reps=96,synthetic=True)
        with next(dest.glob('pooled_*.csv')).open() as f:rows=list(csv.DictReader(f))
        def result(arm,split='discovery',metric='success'):
            return next(r for r in rows if r['design']==arm and r['load']=='solo' and r['metric']==metric and r['split']==split)
        assert abs(float(result('hopper-wing')['estimate'])-1/6)<1e-7
        assert abs(float(result('nominated-hopper','replication')['difference'])+1/3)<1e-7
        assert float(result('line-wing')['difference_low95'])==0
        assert float(result('hopper-wing',metric='restart_given_stop')['estimate'])==1
        assert result('stairs-fast',metric='resumed_given_pause')['estimate']==''
        with gzip.open(next(dest.glob('nominations*.csv.gz')),'rt') as f:nom=list(csv.DictReader(f))
        assert len(nom)==len(cases)*len(LOADS)*len(BASE)
        assert any(r['nominated']=='hopper-funnel' and r['replication_net']=='-12' for r in nom)
        print('Synthetic test passed:',shot.size,'starts,',len(nom),'case-level nominations,',len(rows),'pooled rows. No production results used.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--self-test',action='store_true')
    mode.add_argument('--run',action='store_true',help='Write reports after all 24 rounds are present')
    mode.add_argument('--case',type=int,help='Print matched per-case observations after completion')
    p.add_argument('--module',choices=list(BASE))
    p.add_argument('--load',choices=LOADS)
    opt=p.parse_args()
    if opt.self_test:
        self_test();return
    if (opt.module or opt.load) and opt.case is None:p.error('Select a case with --case N')
    with closing(campaign.read()) as db:
        try:a=production(db)
        except RuntimeError as e:
            if opt.run or opt.case is not None:raise SystemExit(str(e))
            print(e);return
        if opt.case is not None:
            out=None
            for row in a.case_rows(opt.case,opt.module,opt.load):
                if out is None:
                    out=csv.DictWriter(sys.stdout,fieldnames=list(row));out.writeheader()
                out.writerow(row)
        elif opt.run:
            print(a.publish(ROOT))
        else:print('All matched blocks present. Use --run or --case N.')

if __name__=='__main__':main()

