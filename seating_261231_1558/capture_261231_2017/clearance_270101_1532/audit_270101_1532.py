"""Rerun the three-ray controller. Read actual poses only after the controller has finished."""
from pathlib import Path
import sys
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K.parent/'double_stop_270101_1503'))
from loading_270101_1512 import *
from collections import Counter
def read_rows(path,stem):
    with gzip.open(next(path.glob(stem+'_*.csv.gz')),'rt')as f:return list(csv.DictReader(f))
def reproduce(job,p=immediate,off=438000000,controller=guarded,implementation=Motion,face=ref):
    ctrl=replace(controller,mode=p.parked,name=p.name,after=26 if p.return_deg else 14)
    t=make_trial(job,ctrl,{job[0]:shaped(Narrow,p)},off,partial(implementation,profile=p,face=face))
    r=t.trial()
    r.update(high_roll=bool(r['counted_one']and r['shape']in ('caplet','oval')and float(r['tilt'])>75),
             flat_exit=bool(r['counted_one']and r['shape']in ('caplet','oval')and float(r['tilt'])<10))
    return t,r
def inspect_pose(t,h):
    x,st,ev,status=t.arrays
    s=t.s;m=s.model;d=s.data
    d.qpos[:]=x[h];d.qvel[:]=0
    mj.mj_forward(m,d)
    verts=x[h,-7*s.n:].reshape(s.n,7)
    drum=math.degrees(x[h,m.joint('drum').qposadr[0]])
    positions=[];hits=set()
    for j,pose in enumerate(verts):
        R=np.zeros(9);mj.mju_quat2Mat(R,pose[3:]);R=R.reshape(3,3)
        v=s.vs[j]@R.T+pose[:3]
        p=m.body_geomadr[m.nbody-s.n+j]
        rays=''
        for sign in (-1,0,1):
            hit=mj.mj_rayMesh(m,d,p,np.array([sign*3.50+t.dx,-15.1,(22.35 if sign else 22.65)+t.dz]),np.array([0.,1.,0.]))
            if 0<=hit<30.2:
                rays+='LCR'[sign+1];hits.add(j)
        touched=set()
        for c in d.contact:
            if p not in c.geom:continue
            other=c.geom[1]if c.geom[0]==p else c.geom[0]
            touched.add(zones[t.zone[other]])
        positions.append(dict(id=j,rays=rays,x=pose[0],y=pose[1],z=pose[2],
                miny=v[:,1].min(),maxy=v[:,1].max(),minz=v[:,2].min(),maxz=v[:,2].max(),
                radius=max(np.hypot(v[:,0],v[:,2])),yaw=math.degrees(math.acos(min(1.,abs(R[1,2])))),
                tilt=math.degrees(math.acos(min(1.,abs(R[2,1])))),contact='+'.join(sorted(touched))))
    lead=max(positions,key=lambda r:r['y'])
    area=[r for r in positions if r['y']>=-12.375 and r['y']<=s.face and 17.6<=r['z']<=22.85]
    return dict(drum=drum, pocket_n=len(area),hit_n=len(hits),follower_hit=any(j!=lead['id']for j in hits),
        jaw_touch=sum('jaw'in p['contact']for p in positions),**{'lead_'+k:v for k,v in lead.items()})
def checks(t,r):
    x,st,ev,status=t.arrays
    latency=int(r['delay'])
    clock=np.flatnonzero(ev[:,5]); assert 1<=len(clock)<=6
    out=[]
    for h in clock:
        j=h-latency
        block=ev[j-2:j+1,2].any()
        shut=ev[j-2:j+1,4].all()
        known=0<=r['seen']<=h
        ok=known and not block and shut
        code='no_seen'if not known else ('both'if block and not shut else 'beam'if block else 'jaw'if not shut else 'turn'if ev[h,6]else 'pending'if not(ev[h,7]or ev[h,8])else 'veto')
        out.append(dict(**{k:r[k]for k in ('seed','pose','case','shape','load','rep','us','arm','seen','first','turn','delay','attempt','end','counted_one','safe_check','pinch_flag','overlap_flag','lower')},
                        h=int(h),check=len(out),last=h==clock[-1],reason=code,gap=ev[h,1],sample_gap=max(ev[j-2:j+1,1]),
                        beam=bool(block),jaw=not bool(shut),now=bool(ev[h,0]),face=r['face'],**inspect_pose(t,h)))
    return out
def replay(row):
    t,r=reproduce((*key(row),float(row['us']),1))
    delta=[k for k in row if row[k]!=('' if r[k]is None else str(r[k]))]
    assert not delta,(key(row),delta)
    return checks(t,r)
if __name__=='__main__':
    rows=[t for t in read_rows(OUT_J,'wing')if t['arm']=='sweepV75']
    assert len(rows)==801
    run_batch(rows,K/'veto_270101_1532.csv.gz',replay,7)
