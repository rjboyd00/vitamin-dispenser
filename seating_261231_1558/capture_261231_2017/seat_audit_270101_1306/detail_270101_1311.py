"""Static free yaw, logged final inhibit intervals, and contact follow-up."""
from decompose_270101_1309 import *

def yaw_allow(i):
    s=fixture(i,'solo')
    a=s.vs[0][:,[0,2,1]]
    a=a-(a.min(0)+a.max(0))/2
    span,h,f=s.pocket
    angle=np.arange(0,90.01,.1)
    w=np.radians(angle)[:,None]
    x=np.cos(w)*a[:,0]-np.sin(w)*a[:,1]
    y=np.sin(w)*a[:,0]+np.cos(w)*a[:,1]
    z=a[:,2]-a[:,2].min()+f
    clear=np.max(abs(x),axis=1)<=h+1.e-8
    clear&=np.max(abs(y),axis=1)<=span/2+1.e-8
    clear&=np.max(x*x+z*z,axis=1)<=22**2+1.e-8
    assert clear[0]
    d=np.flatnonzero(~clear)
    sy,thin,gap=verify_shape(i)
    return dict(case=i,template=s.target,shape=s.cases[0]['shape'],yaw_scored=not sy,
                nominal_first_break_deg=round(angle[d[0]],1)if len(d)else '>90',
                free_3p1=clear[31],free_6=clear[60],free_15=clear[150],free_30=clear[300],halfturn_gap=gap)

def detail(row,old,v):
    i=int(row['case']);s=fixture(i,row['load']);m=s.model
    j=int(row['idx']);t=int(row['check']);h=t-int(old['delay']);q=v['q'];ev=v['ev'];tr=v['trace']
    gl=m.joint('gl').qposadr[0];gr=m.joint('gr').qposadr[0]
    win=slice(h-2,h+1)
    jaw=q[win][:,[gl,gr]]
    bias=np.array([float(old[k+'_bias'])for k in ['left','right']])
    raw_gap=10.1-jaw.sum(axis=1)
    assert np.allclose(raw_gap,ev[win,1])
    base=bool(np.min(jaw)>3.30)
    biased=bool(np.min(jaw+bias)>3.30)
    minbias=bias.min()
    z=dict(case=i,seed=old['seed'],load=row['load'],rep=row['rep'],outcome=row['outcome'],
        cause=row['cause'],seen=old['seen'],ray_match=row['ray_match'],observed=row['read_veto'],physical=row['actual_veto'],
        gap=raw_gap.max(),real_jaw_pass=base,biased_jaw_pass=biased,min_bias=minbias,
        burst_override=bool((ev[win,3]!=ev[win,4]).any()),beam_flip=bool((ev[win,0]!=ev[win,2]).any()))
    offx,offz=float(old['dx']),float(old['dz'])
    z['aperture_miss']=math.hypot(offx,offz)>.15
    z['shaft_envelope']=min(math.hypot(x+offx,b+offz)for x,b in ((-3.5,22.35),(0,22.65),(3.5,22.35)))-22.-.15
    z['full_fixed']=tr[t:344,j,0,0].max()
    z['full_jaw']=tr[t:344,j,4,0].max()
    z['full_pill']=tr[t:344,j,5,0].max()
    z['post_peak']=tr[t:344,j,:,0].max()
    z['post_fixed_first']=next((k/100-t/100 for k in range(t,344)if tr[k,j,0,0]>0),'')
    dr=q[:,m.joint('drum').qposadr[0]]
    f=s.pocket[2]
    tips=[];actual=[];excess_z=[]
    for k in range(t-2,t+1):
        pose=q[k,-7*s.n:].reshape(-1,7)[j];T=rot(dr[k]);a=T@u.rotation(pose[3:])
        p=T@pose[:3];verts=s.vs[j]@a.T+p
        if s.cases[j]['shape']=='capsule':
            radius=s.cases[j]['width_mm']/2
            flat=s.cases[j]['length_mm']/2-radius
            for sg in [-1,1]:
                tips.append(p[2]+sg*flat*a[2,2]-radius-f)
                actual.append(verts[sg*s.vs[j][:,2]>=flat-1.e-5,2].min()-f)
        exceed=abs(verts[:,0])>s.pocket[1]+.05
        if exceed.any():excess_z.append(verts[exceed,2].min())
    z.update(tip_min=min(tips) if tips else '',mesh_end_min=min(actual) if actual else '',
             mesh_end_max=max(actual) if actual else '',min_z_over_side=min(excess_z)if excess_z else '')
    return z

def output(name,rows):
    with open(here/(name+'_270101_1311.csv'),'x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

if __name__=='__main__':
    yaw=[yaw_allow(i)for i in u.assignment]
    print('yaw',[(k,len(g:=[x for x in yaw if x['yaw_scored']==k]),*[sum(y[c]for y in g)for c in ['free_3p1','free_6','free_15','free_30']])for k in (True,False)])
    with zipfile.ZipFile(here/'replay_270101_1308.zip') as zipf,open(here/'pose_270101_1309.csv') as f:
        out=[]
        for r,old in zip(csv.DictReader(f),archived(),strict=True):
            assert r['seed']==old['seed']
            with np.load(io.BytesIO(zipf.read(r['seed']+'.npz'))) as d:
                out.append(detail(r,old,{k:d[k] for k in d.files}))
    print('inhibits',Counter((r['observed'],r['real_jaw_pass'],r['biased_jaw_pass'],r['burst_override'],r['beam_flip'])for r in out if r['outcome']=='inhibit' and r['physical']=='neither'))
    print('apertures',sum(r['aperture_miss']for r in out),min(r['shaft_envelope']for r in out))
    print('caps',[(r['tip_min'],r['mesh_end_min'],r['mesh_end_max'])for r in out if r['cause']=='capsule support'and r['outcome']=='pocket'])
    print('sides',[(r['case'],r['min_z_over_side'])for r in out if r['cause']=='side'and r['outcome']=='pocket'])
    output('yaw',yaw);output('limits',out)
