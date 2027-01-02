"""A stationary counterpart for the same 17.70 V pocket, feeder, and holdback."""
from rate_270101_1542 import *
from fixture_261231_1615 import vec
CELL=Path(__file__).resolve().parent
def slab(x,y,z):
    lo,hi=np.array([x,y,z]).T
    assert np.all(hi>lo)
    return '<geom type="box" pos="'+vec((lo+hi)/2)+'" size="'+vec((hi-lo)/2)+'"/>'
def resize(s,i,func):
    a=ET.fromstring(s.assets[i])
    v=np.fromstring(a.attrib['vertex'],sep=' ').reshape(-1,3)
    a.set('vertex',vec(func(v)))
    s.assets[i]=ET.tostring(a,encoding='unicode')
@dataclass(frozen=True)
class Table(Jaw):
    def apply(self,s):
        super().apply(s)
        assert np.allclose(s.pocket,[15.48,3.385,17.7]) and abs(s.face-3.105)<1e-6
        assert self.ledge==.65 and self.parked==4
        # Clear a path through the rear wall. The central fixed block replaces the removed material.
        assert '17.2 10.5'in s.static[19]
        s.static[19]=slab((-31,31),(15.2,19.2),(-31,9.65))
        s.static.append(slab((-31,31),(15.2,19.2),(22.15,52)))
        for sign in (-1,1):
            def side(a,b):return sorted((sign*a,sign*b))
            s.static.extend([slab(side(7.35,31),(15.2,19.2),(9.65,22.15)),
                slab(side(4.90,7),(3.105,19.2),(12.95,18.70)),
                slab(side(6,7),(-12.375,3.105),(10.,12.95))])
        s.static.extend([slab((-7,7),(3.105,19.2),(10.,12.95)),slab((-7,7),(3.105,19.2),(18.70,20.70))])
        # Static upstream cap, clipped U stop and side rails. Floor width and V faces stay unchanged.
        rotor=ET.fromstring(s.mechanism[2]);assert rotor.find('joint').get('name')=='drum'
        cap,=[a for a in rotor.findall('geom') if a.get('type')=='cylinder'and '-13.5875' in a.get('pos')]
        s.static.append(ET.tostring(cap,encoding='unicode'))
        def stop(v):
            top=v[v[:,2]>20].copy()
            top[top[:,1]>10,1]=19.2
            return np.vstack((top,[[x,y,18.7]for x in (-4.58,4.58)for y in (3.105,19.2)]))
        resize(s,82,stop)
        def wall(v):
            v[v[:,2]<20,2]=18.70
            return v
        def tail(v):
            v[v[:,1]>0,1]=20.7
            return v
        for i in [102,103]:resize(s,i,wall)
        resize(s,83,tail)
        def geom(i):return '<geom type="mesh" mesh="m%d"/>'%i
        s.static.extend(geom(i)for i in (82,102,103))
        # Reuse coordinate 4 and its driver slot. For this arm its units are mm.
        s.mechanism[2]=('<body gravcomp="1" pos="0 0 0"><inertial pos="0 4 15" mass="6" diaginertia="900 100 900"/>'
            '<joint name="drum" type="slide" axis="0 1 0"/>'+''.join(geom(i)for i in (83,105,106))+'</body>')
slide=Table(**{**vars(park75),'name':'fixedV'})
def labels(s):
    m=s.model
    assert m.nbody-s.n==7 and [int(m.joint(j).bodyid[0])for j in ('ly','ry','drum','gl','gr')]==[2,3,4,5,6]
    z=np.ones(m.ngeom,np.int32)
    z[m.geom_bodyid>=7]=0;z[m.geom_bodyid==1]=2
    z[np.isin(m.geom_bodyid,[2,3])]=3
    z[20:24]=4;z[np.isin(m.geom_dataid,[80,81])]=5
    z[np.isin(m.geom_bodyid,[5,6])]=6
    z[np.isin(m.geom_dataid,[83,105,106])]=7
    z[np.isin(m.geom_dataid,[82,102,103])]=8
    assert (z==0).sum()==s.n and (z==7).sum()==3 and (z==6).sum()==2
    assert np.array_equal(z==7,m.geom_bodyid==4)
    return z
def rig_for(job,p):
    i,l,r,us,stress=job
    opt=replace(guarded,mode=p.parked,after=14)
    s=fixture(i,l,r,us,rig2(shaped(Narrow,p),opt))
    assert s.model.jnt_type[4]==(2 if p==slide else 3)
    return s,opt
if __name__=='__main__':
    for profile in (park75,immediate,slide):
        s,opt=rig_for((12541,'last2',1,62.5,1),profile)
        m=s.model;print(profile.name,s.pocket,s.face,m.ngeom,m.nbody,m.nq)
        print(np.bincount(labels(s)if profile==slide else assign(s)))

