"""Centered floor-supported rolling clearance, actual hulls, continuous roll support bounds. Units mm."""
from pathlib import Path
from dataclasses import dataclass
import csv,gzip,json,sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist
D=Path(__file__).resolve().parent
L=D.parent/'landing_270101_1307'
sys.path.insert(0,str(D.parents[1]/'library'))
from catalog_261231_1610 import Catalog
STAMP='270101_1330'
HEIGHT=np.sqrt(21.8**2-4.58**2)-4.66-.55
EDGE=4.58
TOP=21.28-HEIGHT
W=6.77
SPAN=15.48
FLOOR_RUN=15.305
YAWS=[0,3,5,8,10,15,20]
def cases():
    c={}
    for n,size in [('local',20),('fresh',12)]:
        with gzip.open(L/f'{n}_270101_1319.csv.gz','rt') as f:
            ids={int(r['case']) for r in csv.DictReader(f) if r['insert']=='7962'}
        assert len(ids)==size and not ids.intersection(c)
        c.update({i:n for i in sorted(ids)})
    return c
def save(name,rows):
    with (D/f'{name}_{STAMP}.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
@dataclass(frozen=True)
class Profile:
    name:str
    base:float
    opening:float
    rise:float
    @property
    def slope(self):return .5*(self.opening-self.base)/self.rise
    def at(self,X,Z):
        # p_i <= wall_i. The optimum x translation maximizes a common normal clearance.
        k=self.slope
        g=np.hypot(1.,k)
        left=-.5*self.base-np.min(X+k*Z,1)
        right=.5*self.base-np.max(X-k*Z,1)
        low=-.5*self.opening-X.min(1)
        high=.5*self.opening-X.max(1)
        clearance=np.minimum.reduce([(right-left)/(2*g),(high-low)*.5,(right-low)/(1+g),(high-left)/(1+g)])
        x=np.maximum(left+g*clearance,low+clearance)
        assert np.allclose(x,np.minimum(right-g*clearance,high-clearance))
        return clearance,x
PROFILES=[Profile('straight',W,W,1),Profile('top_only',W,7.32,TOP),
          Profile('early',W,7.32,2.6),Profile('short',W,7.32,1.6),Profile('wide',7.32,7.32,1)]
class Shape:
    def __init__(self,lib,i):
        v=lib.vertices(i).astype(float)
        self.case=i
        self.kind=lib.rows[i]['shape']
        self.w,self.t,self.l=np.ptp(v,0)
        a,t,l=(v-(v.min(0)+v.max(0))/2).T
        self.length=l
        self.a=a
        self.c=-t
        self.diam=pdist(v[:,:2])
        self.span=pdist(v[:,2:])
        self.dmax=self.diam.max()
        # Include every change in which vertex supports the body on the flat floor.
        q=ConvexHull(np.stack([self.a,self.c],1)).equations
        switches=np.mod(np.arctan2(q[:,0],-q[:,1]),2*np.pi)
        r=np.unique(np.r_[np.deg2rad(np.arange(0,360.01,.5)),switches])
        def rot(r):
            co,si=np.cos(r)[:,None],np.sin(r)[:,None]
            return self.a*co+self.c*si,-self.a*si+self.c*co
        self.x,z=rot(r)
        floor=z.min(1)
        mids=.5*(r[:-1]+r[1:])
        assert np.allclose(rot(mids)[1].min(1)*2*np.cos(.5*np.diff(r)),floor[1:]+floor[:-1],rtol=0,atol=1e-8)
        self.z=z-floor[:,None]
        self.r=r
        self.n=r.size
    def limit(self,gap):
        return min(np.min(np.sqrt((22-gap)**2-self.a**2)-(t-t.min()))for t in (self.c,-self.c))
    def poses(self,yaw):
        co,si=np.cos(np.deg2rad(yaw)),np.sin(np.deg2rad(yaw))
        return self.x*co-self.length*si,self.x*si+self.length*co
    def width(self,yaw):
        co,si=np.cos(np.deg2rad(yaw)),np.sin(np.deg2rad(yaw))
        return np.max(self.diam*abs(co)+self.span*abs(si)),np.max(self.diam*abs(si)+self.span*abs(co))
    def evaluate(self,p,yaw):
        X,Y=self.poses(yaw)
        # End reversal adds 180 degrees of yaw. This reflects X and Y exactly. Both sides of the
        # pocket have the same profile and we permit axial centering, so both margins are invariant.
        Z=self.z
        w,l=self.width(yaw)
        assert np.ptp(X,1).max()<=w+1e-6 and np.ptp(Y,1).max()<=l+1e-6
        # Every clearance function between floor switches is a minimum of sinusoids plus constants.
        # Chord interpolation bounds the dip within a step by M*delta**2/8.
        err=self.dmax*(1+2*p.slope)*np.diff(self.r).max()**2/16.
        c,x=p.at(X,Z)
        ix=int(np.argmin(c))
        # Continuing the walls upward is conservative for positive results. Negative examples
        # are separately checked at vertices physically below the rib tops.
        keep=Z[ix]<=TOP-1.e-6
        forced=p.at(X[ix:ix+1,keep],Z[ix:ix+1,keep])[0][0]
        assert forced>=c[ix]-1e-8
        margin=c[ix]-err
        if p.name in ('straight','wide'):
            exact=.5*(p.base-w)
            assert margin-1.e-6<=exact<=c[ix]+1.e-6
            margin=exact
        status='clear'if min(margin,(FLOOR_RUN-l)/2)>=0 else 'rib_conflict_at_sample'if forced<0 and l<=FLOOR_RUN else 'uncertain'
        # Negative witnesses use legal centered axial translations. Separate from any passage
        # partly inside the small unsupported gap upstream of the shelf.
        yy=(Y.max(1)+Y.min(1))*.5
        return dict(model=self.case,shape=self.kind,yaw_deg=yaw,profile=p.name,required_straight_mm=w,
            required_axial_mm=l,end_allowance_mm=(SPAN-l)/2,full_shelf_allowance_mm=(FLOOR_RUN-l)/2,
            min_side_clearance_lower_bound_mm=margin,sampled_min_mm=c[ix],sample_roll_deg=np.rad2deg(self.r[ix]),
            at_low_vertices_mm=forced,unshifted_min_mm=min(np.min(p.base/2+p.slope*Z-abs(X))/np.hypot(1,p.slope),p.opening/2-abs(X).max()),
            max_center_x_adjustment_mm=abs(x).max(),max_center_y_adjustment_mm=abs(yy).max(),status=status)
def run():
    lib=Catalog()
    roster=cases()
    shapes={i:Shape(lib,i)for i in roster}
    rows=[];main=[]
    for i,s in shapes.items():
        nominal=dict(case=i,panel=roster[i],shape=s.kind,width=s.w,thickness=s.t,length=s.l,
                     current_side_clearance_at_flat=(W-s.w)/2,maximum_roll_diameter=s.dmax,
                     headroom_flat=s.limit(0)-HEIGHT,maximum_shelf_nominal=s.limit(0),
                     maximum_shelf_025=s.limit(.25),maximum_shelf_035=s.limit(.35),
                     minimum_roll_headroom_under_closed_plane=22.85-HEIGHT-s.dmax)
        for yaw in YAWS:
            w,l=s.width(yaw)
            nominal[f'w{yaw}']=w
            for profile in PROFILES:
                r=s.evaluate(profile,yaw)
                rows.append(r)
                if profile.name=='early':nominal[f'early_gap{yaw}']=r['min_side_clearance_lower_bound_mm']
        main.append(nominal)
    print('shelf',min((s.limit(.25),i)for i,s in shapes.items()))
    save('models',main);save('sweep',rows)
    totals=[]
    for a in YAWS:
        for p in PROFILES:
            group=[r for r in rows if r['yaw_deg']==a and r['profile']==p.name]
            assert len(group)==32
            q=dict(yaw_deg=a,profile=p.name,opening=p.opening,rise=p.rise,
                worst=min(r['min_side_clearance_lower_bound_mm']for r in group),
                certain_conflicts=sum(r['status']=='rib_conflict_at_sample'for r in group),
                unknown=sum(r['status']=='uncertain'for r in group))
            for clearance in (0,.1,.2,.25):
                q[f'pass_{int(100*clearance):02}']=sum(min(r['min_side_clearance_lower_bound_mm'],
                    r['full_shelf_allowance_mm'])>=clearance for r in group)
            totals.append(q)
            print(q)
    save('summary',totals)
    observed=[]
    with (L/'edge_rolls_270101_1323.csv').open()as f:
        for r in csv.DictReader(f):
            if float(r['tilt'])<=75:continue
            s=shapes[int(r['case'])]
            yaw=float(r['yaw'])
            data=dict(case=s.case,seed=r['seed'],panel=roster[s.case],tilt=float(r['tilt']),yaw=yaw)
            for profile in PROFILES:
                g=s.evaluate(profile,yaw)
                data[profile.name]=g['min_side_clearance_lower_bound_mm']
                data[profile.name+'_status']=g['status']
            observed.append(data)
    assert len(observed)==119
    save('observed',observed)
    for p in PROFILES:
        print(p.name,sum(r[p.name]>=0 for r in observed),sum(r[p.name]>=.1 for r in observed))
if __name__=='__main__':run()
