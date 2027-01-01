"""Paired H24 hopper tests. Import to register geometry, run to validate and export."""
from compare_261231_1437 import *
from dataclasses import asdict
from scipy.spatial import ConvexHull

@dataclass(frozen=True)
class Hopper:
    gap: float=12.0
    slope: float=.67
    bottom: float=45.0
    widen: float=0.0
    cover: str='stock'
    taper: bool=False

SPECS={
    'straight': Hopper(),
    'taper': Hopper(taper=True),
    'shallow': Hopper(slope=.32),
    'steep': Hopper(slope=1.10),
    'narrow': Hopper(gap=10.5),
    'wide': Hopper(gap=15),
    'lifted': Hopper(bottom=49),
    'fan': Hopper(widen=8),
    'raised_cover': Hopper(cover='raised'),
    'skew_cover': Hopper(cover='skew'),
    'bevel_cover': Hopper(cover='bevel'),
    'fan_bevel': Hopper(widen=8,cover='bevel'),
}
PAIRS={}
PROFILES={}
for key,spec in SPECS.items():
    PAIRS[key]=[]
    for alt in (False,True):
        arm='hp_'+key+('_alt' if alt else '_sync')
        shelf=replace(STAGES[START],gap=spec.gap,slope=spec.slope,bottom=spec.bottom)
        add(arm,shelf,base=START)
        # Reuse the exact same right-hand partial teeth and cover generation as START.
        cores[arm]=cores[START]
        settings[arm]=replace(settings[START],wings=alt)
        PROFILES[arm]=spec
        if spec.taper:TAPER[arm]=START
        PAIRS[key].append(arm)
HOPPERS=[name for pair in PAIRS.values()for name in pair]

def cover_vertices(kind):
    # Preserve the seam at y=-30, including both vertical edges.
    if kind=='bevel':
        path=[(-40,88),(-40,61),(-32.5,49.2),(-30,48.6),(-30,88)]
        return [[x,y,z]for x in (-16,16)for y,z in path]
    verts=[]
    for x in (-16,16):
        front=-40+(x+16)*6/32 if kind=='skew' else -40
        low=57 if kind=='raised' else 51-.24*(front+40)
        for y,zmin in [(front,low),(-30,48.6)]:
            verts.extend([[x,y,zmin],[x,y,88]])
    return verts

def wing_vertices(sign,spec):
    # The top is a single plane. An opening that widens downstream grants
    # extra space to a tilted tip without extending either wing into the walls.
    v=[]
    for y,half in [(-69.95,spec.gap/2),(-43.25,(spec.gap+spec.widen)/2)]:
        for x in (half,15.45):
            v.extend([[sign*x,y,spec.bottom],[sign*x,y,spec.bottom+3+spec.slope*(x-half)]])
    return v

before_hopper=rails.reshape
def hopper_shape(name,drum,parts):
    shaped=before_hopper(name,drum,parts)
    if name not in PROFILES:return shaped
    cfg=PROFILES[name]
    result=[]
    for o in shaped:
        if o['id']==65 and cfg.cover!='stock':
            o=dict(o,vertices=cover_vertices(cfg.cover))
        if o['id'] in (130,131) and cfg.widen:
            o=dict(o,vertices=wing_vertices(-1 if o['id']==130 else 1,cfg))
        result.append(o)
    return result
rails.reshape=hopper_shape

def bounds(item):
    # Independent extrema, including during the pulse ramp. The rotor's y
    # range is invariant. Bound its radial extent through every angle.
    v=np.asarray(item['vertices'],float)
    if item['rotor']:
        r=np.hypot(v[:,0],v[:,2]).max()
        return np.array([-r,v[:,1].min(),-r]),np.array([r,v[:,1].max(),r])
    factor={0:0,1:1,2:1,3:.8,4:.8}[item['move']]
    amplitude=factor*np.array([0.,2.7,1.25])
    return v.min(0)-amplitude,v.max(0)+amplitude

def clearances(parts):
    boxes=[bounds(o) for o in parts]
    values={}
    for i,a in enumerate(parts):
        if not a['move']:continue
        for j,b in enumerate(parts):
            if i==j or a['move']==b['move'] and a['move'] in (1,2):continue
            lo,hi=boxes[i];lo2,hi2=boxes[j]
            gap=max(np.maximum(lo-hi2,lo2-hi))
            assert gap>0,(a['role'],b['role'],gap)
            desig='stair' if a['move']<=2 else 'wing'
            if desig=='wing' and b['move'] in (1,2):label='wing_to_stair'
            elif desig=='wing' and b['id']==65:label='wing_to_cover'
            elif desig=='wing' and b['id'] in (130,131):label='wing_to_wing'
            else:label=desig+'_minimum'
            values[label]=min(values.get(label,1e6),round(float(gap),6))
    return values

def validate_hoppers():
    assert len(HOPPERS)==len(set(HOPPERS))==24
    checklist(HOPPERS)
    report=[]
    original=shape(START,'H24')
    defs=set()
    for key,(sync,alt) in PAIRS.items():
        spec=SPECS[key]
        s,m=engine.walls(sync,'H24');t,n=engine.walls(alt,'H24')
        assert s==t and m!=n and s not in defs,key
        defs.add(s)
        for arm in (sync,alt):
            verify(arm)
            g=shape(arm,'H24')
            assert engine.motion(arm)==[18,2.7,1.25,-1,.8,-2,1115,2]
            assert [o['move']for o in g if o['id']>=130]==[3,4 if arm==alt else 3]
            assert [o for o in g if 54<=o['id']<130 and o['id']!=65]==[o for o in original if 54<=o['id']<130 and o['id']!=65]
            assert sum(o['role']=='bottle_shoulder'for o in g)==(0 if spec.taper else 16)
            if spec.taper:assert [o['vertices']for o in g if o['id']<54]==[o['vertices']for o in shape(NARROW,'H24')if o['id']<54]
            for o in g:
                if o['id'] not in (65,130,131):continue
                v=np.array(o['vertices'],float)
                hull=ConvexHull(v)
                assert hull.volume>0 and len(hull.vertices)==len(v)
                if o['id']==65:
                    assert np.allclose(v[v[:,1]==-30,2].min(),48.6)
                else:
                    assert np.isclose(abs(v[v[:,1]==-69.95,0]).min()*2,spec.gap)
                    assert np.isclose(abs(v[v[:,1]==-43.25,0]).min()*2,spec.gap+spec.widen)
            report.append(dict(design=arm,profile=key,motion='opposed' if arm==alt else 'sync',**asdict(spec),**clearances(g)))
    assert engine.walls(PAIRS['straight'][1],'H24')==engine.walls(START,'H24')
    assert max(max(bounds(p)[1][2]for p in shape(a,'H24') if p['move']>=3)for a in HOPPERS)<65
    assert min(np.asarray(p['q'])[:,2].min()-p['length']/2 for p in VALID+HOLD+EXTRA)>80
    return report

def export():
    report=validate_hoppers()
    now=stamp()
    path=ROOT/'input'/f'hopper_specs_{now}.csv'
    with path.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(report[0]));w.writeheader();w.writerows(report)
    changed={name:[{k:o[k]for k in ('id','role','move','vertices')}for o in shape(name,'H24')if o['id'] in (65,130,131)]for name in HOPPERS}
    (ROOT/'input'/f'hopper_vertices_{now}.json').write_text(json.dumps(changed,indent=1))
    print(path,len(report))
if __name__=='__main__':export()
