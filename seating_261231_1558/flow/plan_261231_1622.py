"""Frozen candidate list, seed assignment, and compact outcome schema."""
from fixture_261231_1615 import *
from collections import OrderedDict
from dataclasses import replace
from functools import lru_cache
CANDIDATES=OrderedDict()
for h in HOP:CANDIDATES['hopper-'+h]=Design('hopper',hopper=h)
for s in STEP:CANDIDATES['stairs-'+s]=Design('stairs',stair=s)
for e in ENDS:
    for g in GATES:CANDIDATES['drum-'+e+'-'+g]=Design('drum',end=e,gate=g)
CANDIDATES['drum-matched']=Design('drum',end='matched')
baseline=Design('line',hopper='wing',gate='spring')
for h in HOP:CANDIDATES['line-'+h]=replace(baseline,hopper=h)
for s in STEP[1:]:CANDIDATES['line-stairs-'+s]=replace(baseline,stair=s)
for e in ENDS:
    for g in GATES:
        alt=replace(baseline,end=e,gate=g)
        if alt!=baseline:CANDIDATES['line-'+e+'-'+g]=alt
CANDIDATES['line-matched']=replace(baseline,end='matched',gate='bare')
NAMES=list(CANDIDATES)
assert len(set(CANDIDATES.values()))==len(NAMES)==58
ROUNDS=24
BLOCK=4
COUNT=12717
DT=.00025
CHALLENGE=(2074,12505,3661,12519)
TOTAL=COUNT*ROUNDS*len(LOADS)*len(NAMES)
@lru_cache(maxsize=1)
def catalog():
    lib=Catalog(extended=True)
    assert len(lib.cases)==COUNT and all(r['case_id']==i for i,r in enumerate(lib.cases))
    return lib

def seed(c,l,r):
    return 32000000+(c*len(LOADS)+LOADS.index(l))*ROUNDS+r

def setup(c,name,load,rep,dt=DT):
    ids=[c]*[1,2,5,1][LOADS.index(load)]
    if load=='mixed':
        # Randomize the four followers' order between blocks. The focal body enters first.
        extra=np.random.default_rng(672435+c*20+rep//BLOCK).permutation(CHALLENGE)
        ids.extend(extra.tolist())
    lib=catalog()
    return Scene(CANDIDATES[name],[lib.cases[i] for i in ids],lib,dt)

def rotation(q):
    out=np.empty(9)
    mj.mju_quat2Mat(out,q)
    return out.reshape(3,3)

def orientation(row,mat):
    # Symmetric discs only need to lie flat. Oblong and capsule axes should follow the feed.
    flat=abs(mat[2,1])
    long=abs(mat[1,2])
    align=flat if row['length_mm']<=1.08*row['width_mm'] else long
    if row['thickness_mm']<.88*row['width_mm']:align=min(align,flat)
    return math.degrees(math.acos(min(align,1.)))

def first(mask):
    ids=np.flatnonzero(mask.any(axis=1))
    if len(ids)==0:return None
    t=int(ids[0])
    return t,int(mask[t].argmax())

def blocked(p,end,stop):
    # A no-progress event needs a leader in the fixture and 120 ms of low net travel.
    if end<12:return False
    segment=p[end-12:end+1]
    alive=segment[-1,:,2]>0
    if not alive.any():return False
    score=-segment[-1,:,2] if stop=='hopper' else segment[-1,:,1]
    i=int(np.where(alive,score,-1e9).argmax())
    span=np.ptp(segment[:,i,:3],axis=0)
    if stop=='hopper':return bool(span.max()<1.0 and segment[-1,i,2]>43)
    # Filter periodic rail travel by looking at successive 40 ms mean positions.
    means=segment[:12,i,:3].reshape(3,4,3).mean(1)
    return bool(np.ptp(means,axis=0).max()<1.5 and segment[-1,i,2]>12)

# Times are centiseconds. Zero means no event. Angles are stored in half-degrees + 1.
DTYPE=np.dtype([('code','i1'),('events','<u4'),('nexit','u1'),('passed','u1'),
                ('aligned','u1'),('angle','u1'),('neck','<u2'),('lip','<u2'),
                ('out','<u2'),('overlap','<u2'),('pinch','<u2'),('zone','u1'),
                ('cause','u1'),('entry_id','u1'),('exit_mask','u1')])
EVENTS='success neck_pass approach oriented seat held upstream one double stall overlap_flag pinch_flag stopped restarted focal_pass escaped gate_closed any_in_pocket cleared_all target_exited opened motor_pause motor_resumed'.split()
CAUSE=['pass','numerical','hopper','bed','stairs','transfer','pocket','drive','empty','multiple','pinch','overlap','alignment','follower','escape','identity']
ZONES=['none','hopper','stairs','transfer','rotor']
def score(scene,code,x,stats):
    r=np.zeros((),DTYPE)
    if code or stats[5]>1e-5:
        r['code']=code or -30;r['cause']=1
        r['overlap']=min(65535,round(stats[0]*1000))
        r['pinch']=min(65535,round(stats[-3]*10000))
        r['zone']=int(stats[-2]) if stats[-3]>=.01 else 0
        r['events']=int(stats[0]>.25)<<EVENTS.index('overlap_flag') | int(stats[-3]>=.01)<<EVENTS.index('pinch_flag')
        return r
    n=scene.n
    p=x[:,-7*n:].reshape(len(x),n,7)
    a,b,z=np.moveaxis(p[:,:,:3],-1,0)
    module=scene.design.module
    # Identify first full clearance by the highest vertex at each candidate frame.
    hpass=np.zeros_like(z,dtype=bool)
    if module in ('hopper','line'):
        for i,verts in enumerate(scene.vs):
            lo=np.flatnonzero(z[:,i]<43.5)
            for k in lo:
                if z[k,i]+scene.radii[i]<43.5 or z[k,i]+(verts@rotation(p[k,i,3:])[2]).max()<43.5:
                    hpass[k:,i]=True
                    break
    atlip=(b>=-12.675)&(z>=13)&(z<52)&(np.abs(a)<16)
    if module=='stairs':atlip&=b<5
    h=first(hpass) if module in ('hopper','line') else None
    s=first(atlip) if module!='hopper' else None
    if h:r['neck']=h[0]
    if s:r['lip']=s[0]
    approach=s is not None
    observed=h if module=='hopper' else s
    relevant=hpass if module=='hopper' else atlip
    r['passed']=np.count_nonzero(relevant.any(0))
    r['overlap']=min(65535,round(stats[0]*1000))
    r['pinch']=min(65535,round(stats[-3]*10000))
    r['zone']=int(stats[-2]) if stats[-3]>=.01 else 0
    pinch_flag=stats[-3]>=.01
    overlap_flag=stats[0]>.25
    oriented=False
    for i in range(n):
        ids=np.flatnonzero(relevant[:,i])
        if not len(ids):continue
        ang=orientation(scene.cases[i],rotation(p[ids[0],i,3:]))
        r['aligned']+=ang<=12
        if observed[1]==i:
            r['angle']=round(ang*2)+1;r['entry_id']=1+i
            oriented=ang<=12
    focal_pass=bool(relevant[:,0].any())
    neck_pass=h is not None
    cleared_all=r['passed']==n
    escaped=bool(((np.abs(a)>24)&(z>12)).any() or ((b<-78)&(z>12)).any())
    if module=='hopper':
        # Ignore lateral scatter downstream of the hopper exit.
        escaped=bool(((np.abs(a)>24)&(z>45)).any() or ((b<-78)&(z>45)).any())
    seat=held=upstream=one=double=stall=gate_closed=any_in_pocket=target_exited=opened=False
    motor_pause=motor_resumed=False
    failure='pass'
    if module in ('stairs','hopper'):
        stopped=bool((not observed or observed[0]>34) and blocked(p,34,module))
        restarted=bool(stopped and observed)
        if not observed:
            failure='hopper' if module=='hopper' else 'bed' if (z[-1]<12).any() else 'stairs'
        elif module=='stairs' and not oriented:failure='alignment'
    else:
        t=round(scene.design.drive()[-2]*100)
        j=scene.model.joint('drum').qposadr[0]
        drum=x[:,j]
        opened=abs(drum[t])<math.radians(1)
        stall=bool(abs(drum[-1]-math.pi)>math.radians(2))
        # Under 2 degrees of net rotation over 120 ms while still over 5 degrees short.
        motor_pause=bool(((np.abs(drum[t+12:]-drum[t:-12])<math.radians(2)) &
                          (drum[t+12:]<math.radians(175))).any())
        motor_resumed=motor_pause and not stall
        if scene.design.gate!='bare':
            gate_closed=x[t,scene.model.joint('gl').qposadr[0]]>3.3
        span,half,floor=scene.pocket
        top=-12.375+span
        seated=[]
        for i in range(n):
            if p[t,i,2]<floor or p[t,i,2]>22.25 or p[t,i,1]<-12.5:continue
            ok=True
            for k in (t,t-1,t-2):
                co,si=math.cos(drum[k]),math.sin(drum[k])
                local=np.array([[co,0,-si],[0,1,0],[si,0,co]])
                mat=local@rotation(p[k,i,3:])
                center=local@p[k,i,:3]
                v=scene.vs[i]@mat.T+center
                lo=v.min(0);hi=v.max(0)
                fit=(lo[1]>=-12.425 and hi[1]<=top+.05 and lo[0]>=-half-.05 and hi[0]<=half+.05
                     and np.max(v[:,0]**2+v[:,2]**2)<22.05**2 and floor-.05<=lo[2]<=floor+.25)
                if k==t and fit:any_in_pocket=True
                if scene.cases[i]['shape']=='capsule':
                    radi=scene.cases[i]['width_mm']/2
                    axial=scene.cases[i]['length_mm']/2-radi
                    fit=fit and all(floor-.05<=center[2]+sg*axial*mat[2,2]-radi<=floor+.25 for sg in [-1,1])
                if not fit or orientation(scene.cases[i],mat)>3:ok=False;break
            if ok:seated.append(i)
        seat=opened and len(seated)==1
        if seat:
            lead=seated[0]
            held=upstream=True
            crossings=np.flatnonzero(drum[t:]>=math.pi/4)
            if len(crossings)==0:held=upstream=False
            else:
                for i in range(n):
                    if i==lead:continue
                    if stats[7+i]:held=False
                    for q in p[t:t+crossings[0]+1,i]:
                        v=scene.vs[i]@rotation(q[3:]).T+q[:3]
                        if v[:,1].max()>-12.675:upstream=False
                        if max(v[:,2].min()-22,-14.8-v[:,1].max())<.25:held=False
                        if not held and not upstream:break
        exits=stats[7+n:7+2*n]
        mask=exits>0
        r['nexit']=mask.sum()
        r['exit_mask']=sum(1<<int(i) for i in np.flatnonzero(mask))
        if mask.any():r['out']=round(100*min(exits[mask]))
        one=mask.sum()==1
        double=mask.sum()>1
        target_exited=bool(seat and mask[seated[0]])
        # Distinguish a stopped train at the transfer from a completed seat awaiting rotation.
        stopped=bool(not seat and blocked(p,t,'drum'))
        restarted=bool(stopped and one and not stall)
        if double:failure='multiple'
        elif stall or not opened:failure='drive'
        elif module=='line' and not neck_pass:failure='hopper'
        elif not approach:failure='bed' if (z[t]<12).any() else 'stairs'
        elif not seat:failure='pocket' if any_in_pocket else 'transfer'
        elif not one:failure='empty'
        elif not target_exited:failure='identity'
        elif not held:failure='follower'
    if failure=='pass':
        if escaped:failure='escape'
        elif pinch_flag:failure='pinch'
        elif overlap_flag:failure='overlap'
    success=failure=='pass'
    r['cause']=CAUSE.index(failure)
    env=locals()
    r['events']=sum(1<<i for i,k in enumerate(EVENTS) if env[k])
    return r

def decode(row):
    flags=int(row['events'])
    return dict(outcome=CAUSE[int(row['cause'])],solver_code=int(row['code']),
        exits=int(row['nexit']),exit_mask=int(row['exit_mask']),bodies_passing=int(row['passed']),
        aligned=int(row['aligned']),entry_body=int(row['entry_id']) or None,
        entry_angle_deg=(int(row['angle'])-1)/2 if row['angle'] else None,
        max_overlap_mm=int(row['overlap'])/1000,opposing_ms=int(row['pinch'])/10,
        pinch_zone=ZONES[int(row['zone'])],
        **{k+'_s':int(row[k])/100 or None for k in ['neck','lip','out']},
        **{k:bool(flags & 1<<i) for i,k in enumerate(EVENTS)})
