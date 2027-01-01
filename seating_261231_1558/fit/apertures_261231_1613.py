"""Static convex-proxy section and packing checks. No simulation, no GUI.
Requires the sibling 'library' catalog, saved geometry in 12 trial archives, and NumPy.
"""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import csv
import gzip
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'library'))
from catalog_261231_1610 import Catalog

ARMS = ('stock','ease','dip','crest')
GATES = ('bare','rigid','spring')
TOL = .25
EPS = 1e-6
ANGLES = np.arange(16)*np.pi/8
C,S = np.cos(np.radians(3)),np.sin(np.radians(3))
amax = lambda a: np.max(a,axis=-1)
amin = lambda a: np.min(a,axis=-1)
extent = lambda a: amax(abs(a))


def load(arm,gate):
    key = {'bare':'','rigid':'_fork','spring':'_spring'}[gate]
    folder = 'springs' if gate=='spring' else 'screen'
    with np.load(ROOT/f'traces/{folder}/{arm}{key}__155941.npz',allow_pickle=False) as z:
        return json.loads(str(z['parts']))


def vertices(obj):
    return np.asarray(obj['vertices'],float)


def pieces(parts,number):
    return [vertices(o) for o in parts if o['id']==number]


class Transfer:
    def __init__(self,name):
        self.name=name
        bare,rigid,spring=[load(name,g) for g in GATES]
        self.parts=parts=rigid
        assert rigid==spring
        fixed=lambda g:[o for o in g if o['id'] not in (69,95,132,133)]
        assert fixed(bare)==fixed(rigid)
        for g in (bare,rigid):
            assert np.isclose(min(p[:,0].min() for p in pieces(g,95)),4.875)
        cover = pieces(parts,66)[0]
        k=(cover[:,2].min()-48.6)/8.325
        beta=np.deg2rad(115)
        # Full orbit: y += 2.7 sin(phi), z += 1.25 cos(phi-beta).
        excursion=np.hypot(2.7*k-1.25*np.sin(beta),1.25*np.cos(beta))
        self.minimum=[]
        for side in (1,2):
            moving=[vertices(p) for p in parts if p['move']==side]
            points=moving[-1]
            inner=points[np.isclose(abs(points[:,0]),1.4)&np.isclose(points[:,1],-24.725)]
            assert np.allclose([inner[:,1].min(),inner[:,1].max()],-24.725)
            self.minimum.append(48.6 + k*(30-24.725)-inner[:,2].max()-excursion)
        # On each last vertical end face the central V rises 1:1, capped at 3.63 mm.
        self.gap=min(self.minimum)
        toe,bank,hood=(pieces(parts,i)[0] for i in (62,64,67))
        self.half=bank[:,0].min()
        self.slope=(bank[:,2].max()-toe[:,2].max())/(16-self.half)
        self.grade=(toe[:,2].max()-24)/9
        self.clear=min(hood[np.isclose(hood[:,1],y),2].min()-toe[np.isclose(toe[:,1],y),2].max()
                       for y in (-21.675,-12.675))
        self.pocket=[o for o in parts if o['rotor']]

    def sections(self,x,z):
        # Smallest measured opening at the *last* two moving front faces.
        # Conservative 1:1 extension outside the 5.03 mm plateau onset.
        stair=self.gap-amax(z)-amax(np.maximum(abs(x)-1.4,0)-z)
        # Infinite V prism aligned to toe. Its smallest local roof-to-floor height
        # applies everywhere, including stock where the roof slope differs.
        u=z*np.hypot(1,self.grade)
        toe=self.clear-amax(u)-amax(self.slope*np.maximum(abs(x)-self.half,0)-u)
        return stair,toe


class Pocket:
    """Construct a placement in a convex subset of the actual pocket.
    At high z, the usable width grows due to the flare. Keep the inner straight wall
    for placement and use a separate larger volume bound to rule out some pairs.
    """
    def __init__(self,parts):
        floor,chamfer,wall,flare=(pieces(parts,i)[0] for i in (121,126,127,128))
        self.rad=22.
        self.span=floor[:,1].max()
        self.floor=floor[:,2].max()
        self.wall=wall[:,0].min()
        self.flat=chamfer[:,0].min()
        assert np.allclose([self.span,self.floor,self.wall,self.flat],[12.375,12.95,4.8,3.355])
        assert np.allclose(chamfer[:,2].max()-self.floor,self.wall-self.flat)
        # Upper sum on 8192 slices. Use an upper sum of the flared opening above the vertical
        # wall. Include a nominal circular rotor, larger than the faceted polygons.
        B=flare[flare[:,2].argmax(),0]
        assert 5.70<B<5.75
        z=np.linspace(self.floor,self.rad,8193)
        flare_low=wall[:,2].max()
        flare_high=flare[:,2].max()
        flared=self.wall+(B-self.wall)*np.clip((z[1:]-flare_low)/(flare_high-flare_low),0,1)
        width=np.minimum(flared,self.flat+z[1:]-self.floor)
        self.volume=4*self.span*np.sum(np.minimum(width,np.sqrt(self.rad**2-z[:-1]**2))*np.diff(z))

    def margin(self,x,y,z,t=0):
        """Signed minimum slack. Floor or chamfer contact allowed on lower face."""
        lo=np.maximum(-amin(z),amax(abs(x)-z)-self.flat+t*np.sqrt(2))
        high=amax(np.hypot(x,z+(self.floor+lo)[...,None]))
        return np.minimum.reduce([self.wall-t-extent(x),self.span-t-extent(y),
                                  self.rad-t-high]),lo+amin(z)

    def single(self,x,y,z,t=0):
        margin,lift=self.margin(x,y,z,t)
        return (margin>=-EPS)&(lift<=.25+EPS)

    def angles(self,x,y,z):
        fits=self.single(x,y,z)
        pitch,yaw=fits.copy(),fits.copy()
        for s in (S,-S):
            pitch &= self.single(x,y*C-z*s,z*C+y*s)
            yaw &= self.single(x*C-y*s,x*s+y*C,z)
        return pitch,yaw

    def pairs(self,x,y,z,t):
        """Separate two copies at least t apart by construction on one axis."""
        pairs=[]
        w,l,h=(np.ptp(q,axis=-1) for q in (x,y,z))
        for q,sep in enumerate((l,w,h)):
            shift=(sep+t)[:,None]/2
            v=[x,y,z]
            i=(1,0,2)[q]
            args=[np.concatenate([p-shift,p+shift],axis=1) if j==i else np.concatenate([p,p],axis=1)
                  for j,p in enumerate(v)]
            if (self.margin(*args,t)[0]>=-EPS).any():
                pairs.append(('end','side','stack')[q])
        return '+'.join(pairs)


def rotations(v):
    # Map library length to feed axis +y, then roll about that axis.
    a,b,c=v.T
    return np.stack((a,b,-a,-b)),np.stack((c,)*4),np.stack((-b,a,b,-a))


def aperture(x,y):
    """Centered normal approach through sixteen neck faces with 15 mm apothem."""
    return 15-max(float(np.max(x*np.cos(a)+y*np.sin(a))) for a in ANGLES)


def label(pose):
    return '+'.join(str(angle*90) for angle in np.flatnonzero(pose)) or 'none'


def flags(row,v,ramps,drum):
    v=np.asarray(v,dtype=float)
    dims=np.ptp(v,axis=0)
    assert np.isfinite(v).all() and np.all(dims>0)
    assert np.allclose(v.max(0)+v.min(0),0,atol=1e-4),row['id']
    x,y,z=rotations(v)
    w,l=extent(x),extent(y)
    neck_upright=aperture(v[:,0],v[:,1])
    neck_flat=aperture(x[0],y[0])
    wing=np.minimum(6-w,16.6-l)
    throat=np.minimum(4.875-w,12.675-l)
    gap,_,length=sorted(dims)
    assert np.isclose(dims[2],length) and gap>.675
    active=row['preferred_code'] in ('BI1','BE1','BG1','BJ1','BK1','size00')
    # Constructed backing-safe placements are independent of inlet reachability.
    aligned=drum.single(x,y,z)
    tolerant=drum.single(x,y,z,TOL)
    margin,lift=drum.margin(x,y,z)
    pitch,yaw=drum.angles(x,y,z)
    # Include a crosswise placement in the two-copy search.
    xx,yy,zz=[np.vstack(a) for a in ((x,-y),(y,x),(z,z))]
    pairs=drum.pairs(xx,yy,zz,0)
    pair_t=drum.pairs(xx,yy,zz,TOL)
    too_large=2*row['volume_mm3']>drum.volume+1e-4
    assert not (too_large and pairs),(row['id'],pairs)
    assert not pair_t or pairs
    base={k:row[k] for k in ('id','shape','label','width_mm','thickness_mm','length_mm',
                               'preferred_code','named','selected','geometry_proxy','current','dynamic','tilt','stress')}
    base.update(screen_six=active,neck_end_mm=neck_upright,neck_level_mm=neck_flat,
                wing_half_mm=wing.max(),open_half_mm=throat.max(),
                transverse_span=length>=12-EPS and length<=32+EPS,
                stair_loss=gap<=2.8+EPS and length<=40.025+EPS,
                stair_loss_wide=gap<=3.3+EPS and length<=40.025+EPS,
                drum_nominal=aligned.any(),drum_face=aligned[::2].any(),drum_edge=aligned[1::2].any(),
                drum_allowance=tolerant.any(),pitch3=pitch.any(),yaw3=yaw.any(),
                drum_best_mm=margin.max(),bottom_lift_mm=lift[margin.argmax()],
                two=pairs or ('volume_excludes' if too_large else 'not_shown'),
                two_allowance=pair_t or 'not_shown')
    for ramp in ramps:
        stair,toe=ramp.sections(x,z)
        def route(t):
            # One consistent roll. Thickness projects vertically at the toe angle.
            return ((neck_upright+EPS>=t)&(wing+EPS>=t)&(throat+EPS>=t)&
                    (stair+EPS>=2*t)&(toe+EPS>=2*t)&
                    (aligned if t==0 else tolerant))
        nom=route(0)
        safe=route(TOL)
        assert np.all(nom|~safe)
        for gate in GATES:
            on=gate!='bare'
            bypass=(gap<=3.30+EPS and length<=25.35+EPS) if on else None
            wider=(gap<=3.80+EPS and length<=25.35+EPS) if on else None
            if not nom.any(): verdict='no_centered_pose'
            elif base['stair_loss'] or bypass: verdict='can_bypass'
            elif pairs: verdict='two_shown'
            elif not safe.any() or base['stair_loss_wide'] or wider: verdict='tight'
            else: verdict='candidate'
            yield dict(base,transfer=ramp.name,gate=gate,
                       final_V_mm=stair.max(),toe_V_mm=toe.max(),
                       slit_bypass=bypass,slit_bypass_wide=wider,
                       centered=label(nom),allowance=label(safe),verdict=verdict)


def export(catalog,stamp):
    ramps=[Transfer(k) for k in ARMS]
    assert all(r.pocket==ramps[0].pocket for r in ramps)
    drum=Pocket(ramps[0].pocket)
    print('Pocket volume upper bound',drum.volume,flush=True)
    stats=defaultdict(Counter)
    full=HERE/f'fit_lookup_{stamp}.csv.gz'
    short=HERE/f'fit_selected_{stamp}.csv'
    with gzip.open(full,'xt',newline='',compresslevel=3) as out, short.open('x',newline='') as sel:
        for i,row in enumerate(catalog.rows):
            for k,u in enumerate(flags(row,catalog.vertices(row['id']),ramps,drum)):
                if i==0 and k==0:
                    w=csv.DictWriter(out,fieldnames=list(u))
                    s=csv.DictWriter(sel,fieldnames=list(u))
                    w.writeheader()
                    s.writeheader()
                compact={key:round(float(v),4) if isinstance(v,(float,np.floating)) else
                         int(v) if isinstance(v,(bool,np.bool_)) else v for key,v in u.items()}
                w.writerow(compact)
                if row['selected']: s.writerow(compact)
                subsets=['all','shape '+row['shape']]+(['screen_six'] if u['screen_six'] else [])+[tag for tag in ('selected','current','named','tilt','dynamic','stress') if row[tag]]
                for group in subsets:
                    stat=stats[group,u['transfer'],u['gate']]
                    stat['profiles']+=1
                    stat[u['verdict']]+=1
                    for col in ('drum_nominal','drum_face','drum_edge','drum_allowance','pitch3','yaw3','stair_loss','stair_loss_wide','slit_bypass','slit_bypass_wide','transverse_span'):
                        stat[col]+=int(bool(u[col]))
                    for col in ('neck_end_mm','neck_level_mm','wing_half_mm','open_half_mm','final_V_mm','toe_V_mm'):
                        stat[col[:-3]]+=int(u[col]>=-EPS)
                    stat['nominal']+=int(u['centered']!='none')
                    stat['allowed']+=int(u['allowance']!='none')
                    stat['two_possible']+=int(u['two'] not in ('volume_excludes','not_shown'))
                    stat['two_allowed']+=int(u['two_allowance']!='not_shown')
                    stat['volume_excludes']+=int(u['two']=='volume_excludes')
            if (i+1)%1000==0:print(i+1,'profiles checked',flush=True)
    summary=HERE/f'groups_{stamp}.csv'
    fields=['group','transfer','gate']+list(dict.fromkeys(k for c in stats.values() for k in c))
    with summary.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,restval=0)
        w.writeheader()
        for key,c in stats.items():
            if key[0] in ['all','screen_six'] and key[2]=='spring':print(key,c)
            assert sum(c[k] for k in ('no_centered_pose','can_bypass','two_shown','tight','candidate'))==c['profiles']
            w.writerow(dict(zip(fields[:3],key),**c))
    with gzip.open(full,'rt') as f:
        assert sum(1 for _ in csv.DictReader(f))==12*len(catalog.rows)
    print('Saved',stamp,len(catalog.rows),'profiles,',len(catalog.selected),'selected.')


if __name__=='__main__':
    export(Catalog(),datetime.now().strftime('%y%m%d_%H%M'))
