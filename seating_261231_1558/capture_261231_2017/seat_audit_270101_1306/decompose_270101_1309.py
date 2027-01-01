"""Independent seat decomposition at -20, -10 and 0 ms. Keep historical outcomes as-is."""
from replay_270101_1308 import *
from collections import Counter,defaultdict
import math
from functools import lru_cache
from spacer_270101_1212 import orientation

@lru_cache(None)
def fixture(i,l):
    return u.fixture(i,l,0,62.5,u.assignment[i])
def ac(a):return math.degrees(math.acos(min(1,abs(a))))
def rot(a):
    c,z=math.cos(a),math.sin(a)
    return np.array([[c,0,-z],[0,1,0],[z,0,c]])
@lru_cache(None)
def verify_shape(i):
    f=fixture(i,'solo')
    a=f.vs[0]
    # Nearest vertex comparison after half turns in the pill plane. Enough for congruence if zero.
    v=a@rot(math.pi)
    d=np.sqrt(np.sum((v[:,None]-a[None])**2,axis=2)).min(1).max()
    r=f.cases[0]
    return r['length_mm']<=1.08*r['width_mm'],r['thickness_mm']<.88*r['width_mm'],d

def examine(s,v,row,idx,check):
    q=v['q']
    n=s.n;m=s.model
    span,h,f=s.pocket
    start=check
    dr=q[:,m.joint('drum').qposadr[0]]
    poses=q[:,-7*n:].reshape(len(q),n,7)
    pill=s.cases[idx]
    angles=[];tilt=[];yaw=[];pitch=[];axial=[];head=[];rad=[];width=[];base=[];bends=[];frames=[]
    for t in range(start-2,start+1):
        p=poses[t,idx];local=rot(dr[t]);mat=local@u.rotation(p[3:]);cent=local@p[:3]
        verts=s.vs[idx]@mat.T+cent
        lo=verts.min(0);hi=verts.max(0)
        frames.append(verts)
        angles.append(orientation(pill,mat));tilt.append(ac(mat[2,1]))
        pitch.append(math.degrees(math.asin(min(1,abs(mat[2,2])))))
        yaw.append(math.degrees(math.atan2(abs(mat[0,2]),abs(mat[1,2]))))
        axial.append((lo[1]+12.375,s.face-hi[1]));rad.append(22-np.hypot(verts[:,0],verts[:,2]).max())
        width.append(h-max(abs(lo[0]),abs(hi[0])))
        base.append(lo[2]-f)
        if pill['shape']=='capsule':
            radius=pill['width_mm']/2
            bends.extend([cent[2]+sg*(pill['length_mm']/2-radius)*mat[2,2]-radius-f for sg in (-1,1)])
    axial=np.min(axial,axis=0)
    p=poses[start,idx]
    window=p[2]>=f and p[2]<=22.25 and -12.5<=p[1]<=12.5
    fit=window and min(rad)>=-.05 and min(axial)>=-.05 and min(width)>=-.05 and min(base)>=-.05 and max(base)<=.25
    capsule=not bends or min(bends)>=-.05 and max(bends)<=.25
    strict=fit and capsule and max(angles)<=3 and row['opened']=='True'
    if strict:cause='seated'
    elif not window:cause='center outside'
    elif min(rad)<-.05:cause='rim'
    elif min(axial)<-.05:cause='end'
    elif min(width)<-.05:cause='side'
    elif min(base)<-.05 or max(base)>.25:cause='floor'
    elif not capsule:cause='capsule support'
    elif max(angles)>3:cause='orientation'
    else:cause='drum'
    i=int(row['case'])
    sym,thin,d=verify_shape(i)
    return dict(idx=idx,cause=cause,strict=bool(strict),fit=bool(fit),capsule_ok=bool(capsule),angular_ok=bool(max(angles)<=3),
        angle=max(angles),tilt=max(tilt),yaw=max(yaw),pitch=max(pitch),rim=min(rad),axial_entry=axial[0],axial_stop=axial[1],
        side=min(width),base_min=min(base),base_max=max(base),movement=max(np.linalg.norm(x-frames[-1],axis=1).max()for x in frames),
        ignored_yaw=sym,thin=thin,halfturn_max_vertex_gap=d,signed_long=mat[1,2],signed_normal=mat[2,1],
        center_x=p[0],center_y=p[1],center_z=p[2],width_margin=h*2-pill['width_mm'],length_margin=span-pill['length_mm'])

def clearance(s,v,row,idx,t):
    q=v['q'];n=s.n;m=s.model
    dr=q[:,m.joint('drum').qposadr[0]]
    k=np.flatnonzero(dr[t:]>=math.pi/4)
    until=t+int(k[0]) if len(k) else len(dr)-1
    margin=100.;otherhit=False;enter=100.
    for j in range(n):
        if j==idx:continue
        otherhit|=bool(v['st'][7+j])
        for a in q[t:until+1,-7*n:].reshape(-1,n,7)[:,j]:
            z=s.vs[j]@u.rotation(a[3:]).T+a[:3]
            enter=min(enter,-12.675-z[:,1].max())
            margin=min(margin,max(z[:,2].min()-22,-14.8-z[:,1].max()))
    return dict(follower_clear=bool(not otherhit and margin>=.25),follower_margin=margin if n>1 else '',
                entry_clearance=enter if n>1 else '',follower_rotor=otherhit)

def block(s,v,row,idx,t):
    m=s.model;d=s.data;n=s.n;ev=v['ev'];q=v['q']
    h=t-int(row['delay'])
    span=slice(h-2,h+1)
    gap=ev[span,1]
    read_beam=ev[span,2].any()
    read_jaw=not ev[span,4].all()
    actual_beam=ev[span,0].any()
    actual_jaw=bool((gap>=3.5).any())
    if row['outcome']=='inhibit':assert read_beam or read_jaw
    periods=np.flatnonzero(ev[:,0]);hits=len(periods)
    spanmax=max((len(z)for z in np.split(periods,np.flatnonzero(np.diff(periods)>1)+1)),default=0)
    who=set();rays=set();agree=True
    for j in range(h-2,h+1):
        d.qpos[:]=q[j]
        u.mj.mj_forward(m,d)
        seen=set()
        for a in (-1,0,1):
            x=3.5*a+float(row['dx'])
            z=(22.35 if a else 22.65)+float(row['dz'])
            for k in range(n):
                r=u.mj.mj_rayMesh(m,d,int(m.body_geomadr[m.nbody-n+k]),np.array([x,-15.1,z]),np.array([0.,1.,0.]),None)
                if r>=0 and r<30.2:
                    seen.add(k);rays.add(a)
        if bool(seen)!=bool(ev[j,0]):agree=False
        who.update(seen)
    obs='both' if read_beam and read_jaw else 'beam' if read_beam else 'jaw' if read_jaw else 'neither'
    physical='both' if actual_beam and actual_jaw else 'beam' if actual_beam else 'jaw' if actual_jaw else 'neither'
    def owner(ids):return 'both'if idx in ids and len(ids)>1 else 'leader' if idx in ids else 'other' if ids else 'none'
    trace=v['trace']
    parts=trace[h-3:h+1,:n,4,0].max(0)
    jaws=set(np.flatnonzero(parts>0))
    return dict(read_veto=obs,actual_veto=physical,max_true_gap=max(gap),true_hits=hits,longest_true_run=spanmax,
           beam_owner=owner(who),jaw_owner=owner(jaws),rays='|'.join(map(str,sorted(rays))),ray_match=agree,
           final_jaw_overlap=parts.max(),early_gate=bool(row['seen']!='-1' and int(row['seen'])<75))

def inspect(r,v):
    i=int(r['case']);s=fixture(i,r['load']);n=s.n
    t=int(v['rep'][0]);assert int(v['rep'][3])<0 or int(v['rep'][3])==t
    turn=int(r['turn'])>=0
    people=[examine(s,v,r,k,t)for k in range(n)]
    assert sum(z['strict']for z in people)==int(r['seat']=='True'),(r['seed'],people,r['seat'])
    # Anchor on the exiting body, otherwise on the tablet furthest along the track at final check.
    idx=int(r['exit_mask']).bit_length()-1 if int(r['exit_mask']) else int(np.argmax([x['center_y']for x in people]))
    z=people[idx]
    if int(r['exits']):assert z['strict']==(r['target_exited']=='True')
    result={k:r[k]for k in 'case shape load rep seed insert hardware outcome one success seat held no_warning_one overlap_flag pinch_flag sensor_risk location'.split()}
    result.update(check=t,turned=turn,**z,**block(s,v,r,idx,t))
    result.update(clearance(s,v,r,idx,t))
    if turn and z['strict']:assert result['follower_clear']==(r['held']=='True')
    a=v['trace'];peak=np.unravel_index(a[:344,:,:,0].argmax(),a[:344,:,:,0].shape)
    result.update(overlap_time=a[peak][2],overlap_category=['fixed','hopper','stairs','rotor','jaw','tablet'][peak[2]],overlap_part=int(a[peak][1]))
    for j,name in [(0,'fixed'),(3,'rotor'),(4,'jaw'),(5,'tablet')]:
        p=a[344,idx,j]
        result.update({name+'_depth':p[0],name+'_geom':int(p[1]),name+'_time':p[2],name+'_force_N':p[3],name+'_contacts':int(p[4])})
    return result

if __name__=='__main__':
    with zipfile.ZipFile(here/'replay_270101_1308.zip')as zip:
        out=[]
        for j,r in enumerate(archived()):
            with np.load(io.BytesIO(zip.read(r['seed']+'.npz')))as f:
                a={k:f[k]for k in f.files}
            out.append(inspect(r,a))
    with open(here/'pose_270101_1309.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    singles=[x for x in out if x['one']=='True']
    print('singles',Counter(x['cause']for x in singles))
    print('inhibits',Counter((x['outcome'],x['read_veto'],x['actual_veto'])for x in out if not x['turned']))
    print('touching',Counter((x['cause'],x['fixed_depth']>0,x['jaw_depth']>0)for x in singles))

