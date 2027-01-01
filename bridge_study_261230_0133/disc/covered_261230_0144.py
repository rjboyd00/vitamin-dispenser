"""Covered V feeder and horizontal disk. The trough terminates at the upstream lip."""
from disk_261230_0139 import *
from rail_261230_0142 import rail
import io,hashlib

def case(p):
    c=setup(p,'flare')
    r=rail(p,'roof')
    c.update({k:r[k] for k in ('offset','bank','grade','flat_half','lip_z')})
    c.update(name='roof.disk.flare')
    return c

class Covered(Disk):
    def funnel(self):
        c=self.c
        z=c['top']+c['cover_gap']
        h=c['lane']/2
        assert c['offset']==[0.,-58.,36.] and c['bank']==1.
        # Preserve the sealed feed reservoir and convert it to a world-frame offset.
        self.g.append('<frame pos="0 -58 36">')
        self.loading=True
        Mechanics.funnel(self)
        self.g.pop()
        self.loading=False
        self.box(0,0,110,27,27,2)
        for k in (-1,1):self.box(22.5*k,0,54,8.5,15.2,2)
        self.g.append('</frame>')
        # The feeder is a single fixed housing, flat below. Its base doubles as disk cover.
        self.solid(-31,31,-42.8,h+4,88,92)
        self.solid(-20,20,-77.2,-73.2,z,88)
        self.solid(-20,20,h,h+4,z,88)
        def bed(y):return c['lip_z']+c['grade']*(-y-h)
        levels=[(-73.2,bed(-73.2)),(-h,bed(-h))]
        self.hull([(x,y,t) for y,top in levels for x in (-16,16) for t in (z,top)])
        w=c['flat_half']
        for k in (-1,1):
            self.solid(*sorted([k*16,k*20]),-73.2,h,z,88)
            self.hull([(k*x,y,s) for y,top in levels for x,s in ((w,top),(16,top),(16,top+16-w))])
            side=c['left' if k<0 else 'right']
            # Two nonoverlapping prisms below and above the 37 mm slope change.
            r=side[0][0]
            self.prism([(r,z),(r,37),(k*16,37),(k*16,z)],-h,h)
            self.prism([(r,37),(k*16,52),(k*16,37)],-h,h)
        # The underside follows max(bank height, opening height) so the solids share
        # a face where the high edges of the V meet the roof, with no double volume.
        cross=-40+(21-(16-w))/.75
        for points in [[(-40,21),(cross,16-w),(-30,13.5)],[(-30,13.5),(-h,13.5)]]:
            verts=[]
            for y,n in points:
                for k in (-1,1):
                    verts.extend([(16*k,y,88),(16*k,y,bed(y)+max(16-w,n))])
                    if w+n<16:verts.append(((w+n)*k,y,bed(y)+n))
            self.hull(verts)
        # The rest of the cover ends at the plate perimeter. No obstruction at the feed hole.
        e=c['ecc']
        lo,hi=e-45,e+45
        self.solid(-45,45,h+4,hi,z,z+3)
        for a,b in ((-45,-20),(20,45)):self.solid(a,b,lo,h+4,z,z+3)
        # Stationary flat backing plate at the old pocket floor, with one aperture and tube.
        a,b=c['exit_half']
        y0,y1=2*e-b,2*e+b
        t=c['seat']
        self.solid(-45,45,lo,y0,t-c['plate'],t)
        self.solid(-45,45,y1,hi,t-c['plate'],t)
        for x0,x1 in ((-45,-a),(a,45)):
            self.solid(x0,x1,y0,y1,t-c['plate'],t)
        for x0,x1 in ((-a-3,-a),(a,a+3)):
            self.solid(x0,x1,y0,y1,-31,t-c['plate'])
        for l,u in ((y0-3,y0),(y1,y1+3)):
            self.solid(-a-3,a+3,l,u,-31,t-c['plate'])
        self.box(0,2*e,-54,70,70,2)

class CoveredTrial(DiskTrial):
    geometry=Covered
    def __init__(self,c,init,seed):
        moved=init.copy()
        moved[:,:3]+=c['offset']
        super().__init__(c,moved,seed)
        self.startsig=hashlib.sha256(init.tobytes()).hexdigest()
        self.direction=np.array([0.,1.,-c['grade']])/math.hypot(1,c['grade'])
        self.passed=set()
        self.entries=[]
    def advance(self,goal,speed):
        tq=Trial.advance(self,goal,speed)
        if self.steps%round(.001/self.dt)==0:
            if self.d.ncon:self.full+=int(self.d.solver_niter.max()>=self.m.opt.iterations)
            x,y,z=self.s.q[:,:3].T
            e=self.cfg['ecc']
            a,b=self.cfg['exit_half']
            above=(z>22.5)&((abs(x)>31)|(y<-80)|(y>21))
            middle=(z>=self.cfg['seat'])&(z<=22.5)&(np.hypot(x,y-e)>42.1)
            bad=(z<self.cfg['seat']-1)&(z>=-29)&((abs(x)>a)|(abs(y-2*e)>b))
            self.errors.update(np.flatnonzero(bad|above|middle).tolist())
            for i in np.flatnonzero((z<-29)&(z>-36)):
                if i in self.outlet:continue
                if abs(x[i])<=a and abs(y[i]-2*e)<=b and z[i]>=-31:
                    self.outlet[int(i)]=[round(float(j),5) for j in (self.d.time,x[i],y[i],z[i])]
                else:self.errors.add(int(i))
            for i in np.flatnonzero(y>=-self.cfg['lane']/2-12):
                if i in self.passed:continue
                self.passed.add(int(i))
                axis=orientations(self.s.q[[i]])[0,:,2]
                self.entries.append(round(math.degrees(math.acos(min(1.,abs(float(self.direction@axis))))),4))
        return tq
    def extra(self):
        angles=self.entries
        self.entries=[]
        return dict(pinch_source=self.mon.source,entries=len(angles),lined=sum(v<=15 for v in angles),
                    approach_deg=' '.join(map(str,angles)))

def simulate(job):
    c,seed,n=job
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        start=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(seed)
        s=CoveredTrial(c,start,seed)
        rs=s.run(n)
        assert not warnings and not s.full,(c['pill'],seed,warnings,s.full)
        return rs
    finally:mj.set_mju_user_warning(old)

def batch_roof(seeds,n,workers):
    tag=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/f'roof_{tag}'
    folder.mkdir()
    print(folder,flush=True)
    configs=[case(p) for p in FRESH]
    jobs=[(c,s,n) for s in seeds for c in configs]
    spec=dict(configs=configs,seeds=list(seeds),turns=n,pack_step=.00025,pack_mu=.3,engine=mj.__version__,numpy=np.__version__,python=sys.version.split()[0])
    (folder/f'config_{tag}.json').write_text(json.dumps(spec,indent=2))
    t=time.monotonic()
    buf=io.StringIO()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for j,seq in enumerate(pool.map(simulate,jobs)):
            if not j:
                w=csv.DictWriter(buf,fieldnames=list(seq[0]))
                w.writeheader()
            w.writerows(seq)
            with (folder/f'partial_{tag}.jsonl').open('a') as f:print(json.dumps(seq),file=f)
            print(j+1,seq[0]['pill'],seq[0]['seed'],[(r['drops'],r['status'],r['pinch_ms']) for r in seq],round(time.monotonic()-t,2),flush=True)
    path=folder/f'cycles_{tag}.csv'
    path.write_text(buf.getvalue())
    assert len(path.read_bytes())>=len(buf.getvalue())
if __name__=='__main__':batch_roof(range(7101,7105),2,5)
