"""Call audit_session(session, row) immediately after row=session.trial(). No additional integration.
Uses 10 ms contact snapshots through the first 45 degrees. It can miss short contacts.
Import the project Session module first so spacer_270101_1212 is available.
"""
import numpy as np
import math
from spacer_270101_1212 import mj,orientation,rotation
def ac(a):return math.degrees(math.acos(min(1,abs(a))))
def rot(a):
    c,z=math.cos(a),math.sin(a)
    return np.array([[c,0,-z],[0,1,0],[z,0,c]])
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
        p=poses[t,idx];local=rot(dr[t]);mat=local@rotation(p[3:]);cent=local@p[:3]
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
    sym=pill['length_mm']<=1.08*pill['width_mm']
    thin=pill['thickness_mm']<.88*pill['width_mm']
    d=''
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
            z=s.vs[j]@rotation(a[3:]).T+a[:3]
            enter=min(enter,-12.675-z[:,1].max())
            margin=min(margin,max(z[:,2].min()-22,-14.8-z[:,1].max()))
    return dict(follower_clear=bool(not otherhit and margin>=.25),follower_margin=margin if n>1 else '',
                entry_clearance=enter if n>1 else '',follower_rotor=otherhit)


def audit_session(session,row):
    """Return a flat record. The exiting body is the leader, otherwise use the most advanced center."""
    s=session.s
    q,st,ev,status=session.arrays
    t=int(row['turn'])
    if int(row['solver_code']) or str(row['unresolved'])=='True':
        return dict(diagnosis='unresolved')
    if t<0 or t<2 or t>=len(q):
        return dict(diagnosis='no turn')
    if int(row['exits'])>1:return dict(diagnosis='multiple')
    idx=int(row['exit_mask']).bit_length()-1
    if idx<0:idx=int(np.argmax(q[t,-s.n*7:].reshape(-1,7)[:,1]))
    v=dict(q=q,st=st)
    result=examine(s,v,{k:str(x)for k,x in row.items()},idx,t)
    result.update(clearance(s,v,row,idx,t))
    m=s.model;d=mj.MjData(m)
    leader=m.nbody-s.n+idx
    rotor=int(m.joint('drum').bodyid[0])
    jaws={int(m.joint(name).bodyid[0])for name in ('gl','gr')}
    angle=q[:,m.joint('drum').qposadr[0]]
    depths=dict(fixed=0.,jaw=0.,rotor=0.,other_pill=0.,other=0.)
    for k in range(t,len(q)):
        if angle[k]>math.pi/4:break
        d.qpos[:]=q[k]
        mj.mj_forward(m,d)
        for c in d.contact:
            pair=list(m.geom_bodyid[c.geom])
            if leader not in pair or c.dist>=0 or c.efc_address<0:continue
            b=pair[1-pair.index(leader)]
            category='fixed' if b==0 else 'jaw' if b in jaws else 'rotor' if b==rotor else 'other_pill' if b>=m.nbody-s.n else 'other'
            depths[category]=max(depths[category],float(-c.dist))
    result.update({'snapshot_'+key+'_mm':z for key,z in depths.items()})
    result['diagnosis']=result['cause']
    return result
