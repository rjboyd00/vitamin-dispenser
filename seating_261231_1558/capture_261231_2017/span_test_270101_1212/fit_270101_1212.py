"""Lower bounds via explicit rigid placements in the stock line-wing drum. Units mm."""
from pathlib import Path
import os,sys,math,csv,json
for var in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'library'))
from catalog_261231_1610 import Catalog
HARD=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
def part(i):
    return np.array(next(p['vertices']for p in HARD if p['id']==i))
# Prove the intersection of these halfspaces is free of each rotor component.
def limits():
    assert {g['id']for g in HARD if g['rotor']}==set(range(121,130))
    assert abs(part(121)[:,2].max()-12.95)<1e-5
    for i in (122,126):
        p=part(i)
        assert np.min(np.abs(p[:,0])-p[:,2])>=-9.595-1e-5
    for i in (123,124,127,128):
        assert np.min(np.abs(part(i)[:,0]))>=4.8-1e-5
    assert abs(part(125)[:,1].max()+12.375)<1e-5 and abs(part(129)[:,1].min()-12.375)<1e-5
    # Upper bound on the central cavity area. Ignore the inward curve above the flared walls.
    p=part(128)
    far=p[p[:,0].argmin()]
    tip=p[p[:,2].argmax()]
    assert np.allclose(far,[4.8,-12.375,18.561],atol=.0001)
    assert 5.734<tip[0]<5.736 and 21.239<tip[2]<21.240
    # Top strip uses full flare mouth width; maximum circle chord here is smaller than 11.48 mm.
    return 1.445*(6.71+9.6)/2+(18.561-14.395)*9.6+(21.240-18.561)*(9.6+11.48)/2+(22-21.239)*11.48+.01

def cross_section(x,z,gap):
    # Valid central Z interval over all vertices, for zero transverse translation.
    if abs(x).max()>4.8-gap:return None
    low=max(12.95+gap-z.min(),9.595+math.sqrt(2)*gap+(abs(x)-z).max())
    high=(np.sqrt((22-gap)**2-x*x)-z).min()
    if high-low<1.e-6:return None
    return (low+high)/2

def pose(v,span,mode,degree,g):
    # Proper rotating frames. From catalog width, thickness, length to drum x, y, z.
    a,b,c=v.T
    x,y,z={'long':(a,c,-b),'edge':(a,b,c),'cross':(c,-a,-b)}[mode]
    t=math.radians(degree)
    return np.c_[x*math.cos(t)+z*math.sin(t),y,z*math.cos(t)-x*math.sin(t)]
def search(v,span,g):
    fit=pair=None
    gap=g+.0001
    for mode in ('long','edge','cross'):
        for a in (0,90,45,135,15,165,30,150,60,120,75,105):
            r=pose(v,span,mode,a,g)
            x,y,z=r.T
            dy=np.ptp(y)
            if dy+2*gap>span:break
            off=cross_section(x,z,gap)
            if off is None:continue
            mid=-12.375+span/2
            if fit is None:fit=(mode,a,0.,mid,off)
            if dy*2+3*gap<=span:
                pair=(mode,a,'axial',0.,mid,off,0.,dy+gap,0.)
                return fit,pair
            # Distinct radial, transverse, and oblique witness pairs with separating plane.
            u=math.radians(a)
            for label,s,k in [('stack',0.,1.),('side',1.,0.),('tilted',math.sin(u),math.cos(u))]:
                if label=='tilted' and a in (0,90):continue
                d=np.ptp(x*s+z*k)+gap
                dx,dz=s*d,k*d
                if abs(x).max()+abs(dx)/2>4.8-gap or np.ptp(z)+abs(dz)>9.05-2*gap:continue
                center=cross_section(np.r_[x-dx/2,x+dx/2],np.r_[z-dz/2,z+dz/2],gap)
                if center is not None:
                    pair=(mode,a,label,0.,mid,center,dx,0.,dz)
                    return fit,pair
    return fit,pair

def verify(v,span,fit,pair,g):
    if not fit:return
    def margins(p):
        x,y,z=p.T
        return min(z.min()-12.95,4.8-abs(x).max(),22-np.hypot(x,z).max(),
                   (z-abs(x)-9.595).min()/math.sqrt(2),y.min()+12.375,span-12.375-y.max())
    r=pose(v,span,*fit[:2],g)
    assert margins(r+fit[2:])>=g
    if not pair:return
    c=np.array(pair[3:6]);delta=np.array(pair[6:])
    r=pose(v,span,*pair[:2],g)
    left,right=r+c-delta/2,r+c+delta/2
    normal=delta/np.linalg.norm(delta)
    assert min(margins(left),margins(right),(right@normal).min()-(left@normal).max())>=g

def run(g=.2):
    outer=limits()
    cat=Catalog(extended=True)
    names={}
    with (ROOT/'library/crosswalk_261231_1610.csv').open() as stream:
        for r in csv.DictReader(stream):
            if r['origin']=='Korean registry': names.setdefault(int(r['id']),set()).add(int(r['mesh_id']))
    assert len(names)==12502 and sum(map(len,names.values()))==12505
    rows=[]
    for m in cat.rows:
        i=m['id'];v=np.asarray(cat.vertices(i),dtype=float)
        width,h,L=np.ptp(v,axis=0)
        assert np.max(abs(v.max(0)+v.min(0)))<.00005
        span=L+1.2
        stock=min(24.75,span)
        fit,pair=search(v,stock,g)
        verify(v,stock,fit,pair,g)
        aligned=L+2*(g+.0001)<=24.75 and cross_section(v[:,0],-v[:,1],g+.0001) is not None
        full=fit
        if not fit and stock<24.75:
            full,dub=search(v,24.75,g)
            verify(v,24.75,full,dub,g)
        ok=span<=24.75
        row=dict(id=i,registry_ids=' '.join(str(j)for j in sorted(names.get(i,[]))),shape=m['shape'],L=L,W=width,T=h,
                 volume=m['volume_mm3'],requested_span=span,axial_room=int(ok),stock_aligned=int(aligned),stock_single=int(bool(full)),
                 short_aligned=int(ok and aligned),short_single=int(ok and bool(fit)),short_double=int(ok and bool(pair)),
                 short_long_pair=int(ok and bool(pair) and pair[0]=='long'),short_stack=int(ok and bool(pair) and pair[0]=='long' and pair[1]==0 and pair[2]=='stack'),
                 min_gap=g,stock_single_pose=json.dumps(full),short_single_pose=json.dumps(fit if ok else None),short_pair_pose=json.dumps(pair if ok else None))
        rows.append(row)
        if i in [2074,3661,12519,12590]:print(row,flush=True)
    def report(rows):
        return dict(total=len(rows),**{k:sum(r[k] for r in rows)for k in ('axial_room','stock_aligned','stock_single','short_aligned','short_single','short_double','short_long_pair','short_stack')})
    summary=dict(gap_mm=g,registry=report([r for r in rows if r['registry_ids']]),
                 registry_ids=report([r for r in rows for j in r['registry_ids'].split()]),all=report(rows),area_overestimate=outer)
    print(summary,flush=True)
    if '--save' in sys.argv:
        with (HERE/'witnesses_270101_1212.csv').open('x',newline='')as f:
            w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
        with (HERE/'counts_270101_1212.json').open('x')as f:json.dump(summary,f,indent=2)
if __name__=='__main__':run(float(sys.argv[1]) if len(sys.argv)>1 else .2)

