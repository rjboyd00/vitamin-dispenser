"""Trim the inner vertical walls of both wings. Compare identical starts without changing any other part."""
from slip_270101_1445 import *
import xml.etree.ElementTree as ET
from trace_270101_1212 import mesh
class Trimmed(Long):
    per_side=.4
    def hopper(self):
        super().hopper()
        for i in [0,1]:
            el=ET.fromstring(self.assets[i])
            v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
            x=np.abs(v[:,0]);inner=x<6.01
            assert inner.sum()==4 and np.allclose(x[inner],6)
            next_x=min(x[~inner]);next_y=abs(v[np.argmin(abs(x-next_x)),1])
            assert 6+self.per_side<next_x
            fraction=self.per_side/(next_x-6)
            v[inner,0]=np.sign(v[inner,0])*(6+self.per_side)
            v[inner,1]=np.sign(v[inner,1])*((1-fraction)*abs(v[inner,1])+fraction*next_y)
            v[inner & (v[:,2]>0),2]+=self.per_side*.67
            el.set('vertex',' '.join(map(str,v.ravel())))
            self.assets[i]=ET.tostring(el,encoding='unicode')
class Wide(Trimmed):per_side=1.6
def clearance():
    rows=[]
    for cls in (Long,Trimmed,Wide):
        tr=make_trial((3347,'pile',0,62.5,1),guarded,{3347:cls},271000000,Local)
        m=tr.s.model;d=tr.s.data
        h=6+getattr(cls,'per_side',0)
        w=[mesh(m,i)+m.body(m.geom_bodyid[i]).pos for i in (114,115)]
        opening=w[0][:,0].min()-w[1][:,0].max()
        assert abs(opening-2*h)<2e-5
        maxrad=max(np.hypot(v[:,0],v[:,1]+56.6).max() for v in w)
        min_z=min(v[:,2].min() for v in w)
        railmax=max(mesh(m,j)[:,2].max() for j in range(116,141))+1.25
        _,_,_,_,rad,lift,_,_=tr.s.design.drive()
        gaps=[]
        for deg in range(0,360,2):
            for side,names in enumerate([('ly','lz'),('ry','rz')]):
                a=np.deg2rad(deg+180*side)
                d.joint(names[0]).qpos[0]=rad*np.sin(a)
                d.joint(names[1]).qpos[0]=lift*np.cos(a-np.deg2rad(115))
            mj.mj_forward(m,d)
            for g in (114,115):
                # Check all fixed parts once, rail pieces at every prescribed phase.
                for j in (range(0,141) if deg==0 else range(116,141)):
                    if j in (114,115):continue
                    dist=mj.mj_geomDistance(m,d,g,j,100.,None)
                    gaps.append((dist,g,j,deg))
        a=min(gaps);b=min(q for q in gaps if q[2]>=116)
        assert a[0]>0 and b[0]>=min_z-railmax-1.e-4 and maxrad<16.2
        rows.append(dict(opening=round(opening,4),removed_each=h-6,rim_to_bottle_bound=16.2-maxrad,clear_to_rail_bound=min_z-railmax,
                    nearest_mm=a[0],wing=a[1],fixed_id=a[2],sampled_rail_mm=b[0],rail=b[2],deg=b[3],
                    inner_top_z=48+.67*(h-6),nominal_base_z=min_z))
    with open(OUT/'clearance_270101_1446.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(rows,flush=True)
original=sim.simulate
def observed(tr,*args):
    code,x,st,rep=original(tr,*args)
    p=x[:,-tr.s.n*7:].reshape(len(x),tr.s.n,7)
    y,z=p[:,:,1],p[:,:,2]
    step=(y>=-21.675)&(z>13)&(z<=43.5)
    lip=(y>=-12.675)&(z>13)&(z<=43.5)
    below=(z<13)&(y<-21.675)
    lately=((y[-61:,:]<-28)&(z[-61:,:]>13)&(z[-61:,:]<43.5)).all(axis=0)
    span=np.ptp(y[-60:,:].reshape(3,20,-1).mean(1),axis=0)
    note.aux=dict(ramp_count=int(step.any(axis=0).sum()),lip_count=int(lip.any(axis=0).sum()),
        low_body_count=int(below.any(axis=0).sum()),stranded_count=int(np.count_nonzero(lately & (span<1.5))),
        behind_count=int(np.count_nonzero(y[-1,:]<-28)),above_count=int(np.count_nonzero(z[-1,:]>43.5)))
    return code,x,st,rep
sim.simulate=observed
def change(job,o,models,offset,klass):
    return make_trial(job,o,{job[0]:note.cls},offset,klass)
sim.make_trial=change
def chosen(q):
    job,note.cls=q
    r=enrich(job)
    return dict(**r,**note.aux,opening_mm={Long:12.,Trimmed:12.8,Wide:15.2}[note.cls])
if __name__=='__main__':
    if not (OUT/'clearance_270101_1446.csv').exists():clearance()
    keys=[(i,l,r,62.5,'reference',271000000)for r in range(6)for i in G for l in (['solo','pile']if r<3 else ['pile'])]
    keys.extend([(3347,'pile',r,62.5,'reference',90000000)for r in (0,1)])
    keys+=[(i,l,r,31.25,k,o) for i,l,r,us,k,o in keys if r<2 or i==3347]
    jobs=[(k,c)for k in keys for c in (Long,Trimmed,Wide)]
    with ThreadPoolExecutor(2)as pool,open(OUT/'openings_270101_1446.csv','x') as out:
        writer=None
        for j,r in enumerate(pool.map(chosen,jobs)):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(r));writer.writeheader()
            writer.writerow(r);out.flush()
            if j%18==0:print(j,len(jobs),r['case'],r['opening_mm'],r['arrived'],flush=True)
