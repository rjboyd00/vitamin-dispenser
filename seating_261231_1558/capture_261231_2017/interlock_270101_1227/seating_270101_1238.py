"""Replay actual singles and resolve the strict pocket classifier without changing it."""
from package_270101_1236 import Combined,Trial,three,rotation,D,lib,batch,math,np
from audit_270101_1237 import load
from spacer_270101_1212 import orientation,mj
def audit(r):
    i,l,j=int(r['case']),r['load'],int(r['rep'])
    s=Combined(i,l,'shelf',62.5)
    tr=Trial(s,i,l,j,62.5,1)
    y=tr.inspect(three)
    for k,v in y.items(): assert str(v)==r[k],(k,v,r[k])
    x,st,ev,status=tr.arrays
    p=y['exit_mask'].bit_length()-1
    assert y['exit_mask']==1<<p
    start=y['turn']
    m=s.model;d=s.data
    tooth=m.joint('drum').qposadr[0]
    a=x[:,tooth]
    until=start+int(np.where(a[start:]>=math.pi/4)[0][0])
    span,h,floor=s.pocket
    angles=[];flat=[];rad=[];low=[];front=[];sides=[];changes=[];poses=[]
    part=p+m.nbody-s.n
    touched=set()
    leader_clear=100.
    for k in range(start-2,until+1):
        q=x[k,-7*s.n:].reshape(-1,7)
        co,si=math.cos(a[k]),math.sin(a[k])
        local=np.array([[co,0,-si],[0,1,0],[si,0,co]])
        mat=local@rotation(q[p,3:])
        center=local@q[p,:3]
        v=s.vs[p]@mat.T+center
        if k<=start:
            angles.append(orientation(s.cases[p],mat))
            flat.append(math.degrees(math.acos(min(1.,abs(mat[2,1])))))
            rad.append(22.-np.max(np.hypot(v[:,0],v[:,2])))
            low.append(v[:,2].min()-floor)
            front.append(min(v[:,1].min()+12.375,s.face-v[:,1].max()))
            sides.append(h-max(abs(v[:,0])))
            poses.append(v)
        if k<start:continue
        d.qpos[:]=x[k];d.qvel[:]=0
        mj.mj_forward(m,d)
        for c in d.contact:
            parts=list(m.geom_bodyid[c.geom])
            if part not in parts:continue
            other=parts[1-parts.index(part)]
            if other==0:touched.add('housing')
            elif other>=m.nbody-s.n:touched.add('follower')
            else:touched.add(m.joint(m.body_jntadr[other]).name)
        for u,pos in enumerate(q):
            if u==p:continue
            w=s.vs[u]@rotation(pos[3:]).T+pos[:3]
            leader_clear=min(leader_clear,max(w[:,2].min()-22,-14.8-w[:,1].max()))
    fit=min(rad)>-.05 and min(front)>=-.05 and min(sides)>=-.05 and min(low)>=-.05 and max(low)<=.25
    angle=max(angles);plane=max(flat)
    this_seat=fit and angle<=3 and y['opened']
    assert this_seat==y['target_exited']
    delta=max(np.linalg.norm(v-poses[-1],axis=1).max()for v in poses)
    if this_seat:issue='meets pose rule'
    elif fit and angle>3:issue='orientation'
    elif min(rad)<-.05:issue='radius'
    elif min(front)<-.05:issue='ends'
    elif min(sides)<-.05:issue='width'
    elif min(low)<-.05 or max(low)>.25:issue='floor'
    else:issue='angle of drum'
    follower=leader_clear>=.25 and not any(st[7+t]for t in range(s.n)if t!=p)
    return [dict(case=i,shape=r['shape'],load=l,rep=j,seed=r['seed'],exit_index=p,issue=issue,original=y['outcome'],
           strict_pose=this_seat,meets_bounds=fit,max_angle_deg=angle,max_tilt_deg=plane,
           min_radial_gap=min(rad),min_end_gap=min(front),min_side_gap=min(sides),
           min_floor_gap=min(low),max_floor_gap=max(low),movement_mm=delta,other_clear=follower,
           fixed_contact='housing'in touched,jaw_contact=bool(touched&{'gl','gr'}),contacts=' '.join(sorted(touched)),
           overlap=y['overlap_flag'],pinch=y['pinch_flag'],unsafe=y['unsafe_command'],clip=r['clip_possible'])]
if __name__=='__main__':
    singles=[x for x in load('package',800)if x['hardware']=='Combined'and x['stress']=='1' and x['us']=='62.5'
             and int(x['rep'])<4 and x['load']!='mixed'and x['one']=='True']
    assert len(singles)==115
    batch(singles,'placement_270101_1238.csv.gz',audit,5)
