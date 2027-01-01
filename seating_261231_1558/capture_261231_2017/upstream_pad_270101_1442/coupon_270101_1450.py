"""First rebound of the same six free bodies from a flat model surface. No measured properties."""
from loads_270101_1443 import *
def contacts(i):
    s=make_trial((i,'solo',0,62.5,1),guarded,{i:Long},271000000,Local).s
    v=s.vs[0]
    vertices=' '.join(f'{x:.9g}'for x in v.ravel())
    prefix=s.xml.split('<asset>')[0].replace('-9810','0')
    xml=prefix+f'''<asset><mesh name="x" vertex="{vertices}"/></asset>
    <worldbody><geom type="box" pos="0 0 -3" size="32 32 3"/>
    <body><freejoint/><geom type="mesh" mesh="x" mass="{s.cases[0]['mass_g']}" contype="1" conaffinity="3" priority="0" friction=".30 .003 .022"/></body></worldbody></mujoco>'''
    m=mj.MjModel.from_xml_string(xml)
    assert np.max(abs(m.opt.gravity))==0
    d=mj.MjData(m)
    for pose,k,q in [('tip',2,[1,0,0,0]),('face',1,[.5**.5,.5**.5,0,0])]:
        for us in [62.5,31.25]:
            m.opt.timestep=us*1e-6
            for vx in (0,360):
                for a,(zone,tau,z,mu) in ARMS.items():
                    if zone!='both':continue
                    m.geom_solref[0]=[tau,z];m.geom_friction[0,0]=mu
                    mj.mj_resetData(m,d)
                    d.qpos[2]=.05-v[:,k].min()
                    d.qpos[3:]=q;d.qvel[:3]=[vx,0,-800]
                    n=0;peak=0;slip=0;overlap=0
                    for j in range(round(.02/m.opt.timestep)):
                        mj.mj_step(m,d)
                        if not d.ncon:
                            if n:break
                            continue
                        n+=1
                        total=0.
                        for h in range(d.ncon):
                            c=d.contact[h];w=np.empty(6)
                            mj.mj_contactForce(m,d,h,w)
                            total+=w[0]*1e-6
                            idx=c.efc_address
                            if idx>=0:slip+=max(0.,-w[1:3]@d.efc_vel[idx+1:idx+3])*m.opt.timestep*1e-6
                            overlap=max(overlap,-c.dist)
                        peak=max(peak,total)
                    assert peak>0 and d.ncon==0
                    yield dict(case=i,pose=pose,us=us,vx=vx,vz=-800,arm=a,up_sum_N=peak,vertical_ratio=d.qvel[2]/800,
                        shear_mJ=slip,duration_ms=n*us/1000,overlap_mm=overlap,out_x=d.qvel[0])
if __name__=='__main__':
    rows=[r for i in G for r in contacts(i)]
    with open(OUT/'coupon_270101_1450.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('First impacts',len(rows))
