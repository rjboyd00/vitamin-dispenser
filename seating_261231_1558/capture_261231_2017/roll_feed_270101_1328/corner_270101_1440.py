"""Two convex parts retain the break in slope above each tapered pocket base."""
from transfer_270101_1438 import *
from trace_270101_1212 import mesh
def separate(s):
    k,=[j for j,body in enumerate(s.mechanism)if 'name="drum"' in body]
    for tag in [102,103]:
        item=ET.fromstring(s.assets[tag])
        v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
        assert v.shape==(10,3)
        side=np.sign(v[0,0])
        span=np.unique(v[:,1])
        xbase,xupper=abs(v[0,0]),abs(v[3,0])
        zbase,corner,ztop=v[0,2],v[4,2],v[3,2]
        assert zbase<corner<ztop and xbase<xupper<4.58
        blocks=[]
        for ring in ([(xbase,zbase),(4.58,zbase),(4.58,corner),(xupper,corner)],
                     [(xupper,corner),(4.58,corner),(4.58,ztop),(xupper,ztop)]):
            blocks.append(s.hull([[side*x,y,z]for y in span for x,z in ring]))
        original=f'<geom type="mesh" mesh="m{tag}"/>'
        assert s.mechanism[k].count(original)==1
        s.mechanism[k]=s.mechanism[k].replace(original,''.join(blocks))
@dataclass(frozen=True)
class Exact(Fit):
    def apply(self,s):
        super().apply(s)
        if s.bank_specs[1]>0:separate(s)
@dataclass(frozen=True)
class Individual(Seat):
    def apply(self,s):
        super().apply(s)
        separate(s)
@dataclass(frozen=True)
class Chamfer(Inlet):
    def apply(self,s):
        super().apply(s)
        separate(s)
fixed=Exact('corner')
single=Exact('corner_one',family=(3.,))
personal=Individual('corner_each',bank_slope=.30,customize=True)
small=Chamfer('flare708',taper=.155)
big=Chamfer('flare732',taper=.275)
def path_width(s,tags,at):
    m=s.model;values=[];turn=m.joint('drum').bodyid[0]
    for j in np.flatnonzero(m.geom_bodyid==turn):
        idx=int(m.geom_dataid[j])
        if idx<0 or m.geom_type[j]!=7 or m.mesh(idx).name not in tags:continue
        v=mesh(m,j)
        f=m.mesh_face[m.mesh_faceadr[idx]:m.mesh_faceadr[idx]+m.mesh_facenum[idx]]
        edges=v[f][:,:,[0,2]]
        a=edges.reshape(-1,2);b=np.roll(edges,1,axis=1).reshape(-1,2)
        test=(a[:,1]-at)*(b[:,1]-at)<0
        aa=a[test];bb=b[test]
        values.extend(aa[:,0]+(bb[:,0]-aa[:,0])*(at-aa[:,1])/(bb[:,1]-aa[:,1]))
    return min(x for x in values if x>0)-max(x for x in values if x<0)
def audit(i,o,panel,exact):
    s=fixture(i,'solo',0,62.5,rig2(shaped(Narrow,o),guarded))
    f=s.pocket[-1]
    if hasattr(s,'bank_specs'):
        toe,h,_=s.bank_specs;end=3.385
    else:toe=3.385;end=toe+o.taper;h=o.rise
    if h==0:return []
    tags={'m102','m103'}if not exact else {f'm{k}'for k in range(105,109)}
    arr=[]
    for frac in (.1,.5,.999,1.001,1.4):
        z=min(21.27,f+h*frac)
        intended=2*(toe+(end-toe)*min(1.,(z-f)/h))
        contact=path_width(s,tags,z)
        expected=intended if exact else 2*(toe+(end-toe)*(z-f)/(21.28-f))
        assert abs(expected-contact)<2e-5,(i,o,z,expected,contact)
        arr.append(dict(case=i,panel=panel,arm=o.name,exact=exact,height=z,intended=intended,compiled=contact,difference=contact-intended))
    return arr
def check():
    rows=[]
    for group_id,models in [('C',restricted(C)),('D',restricted(D4)),('E',E)]:
        for i in models:
            for o,is_new in [(sides,False),(fixed,True)]:
                rows.extend(audit(i,o,group_id,is_new))
    for o,is_new in [(wide,False),(big,True),(small,True),(personal,True),(single,True)]:rows.extend(audit(3209,o,'example',is_new))
    with (root/'profiles_270101_1440.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('widths',len(rows),max(abs(q['difference'])for q in rows if q['exact']))
def eval_job(job):
    i=job[0]
    p,off=(E,173000000)if i in E else (C,121000000)if i in C else (D4,146000000)
    return try_all(job,[fixed],p,off,engine=Measure)
if __name__=='__main__':
    check()
    jobs=plans(E,range(3))+plans(restricted(C),range(3))+plans(restricted(D4),range(3),31.25)
    np.random.default_rng(84569).shuffle(jobs)
    batch_run(jobs,'corner_270101_1440.csv.gz',eval_job,5)

