"""Dimensions mm, grams of assumed whole unit, and idealized rigid profiles."""
from pathlib import Path
import json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DATA={
 'far10': ('Farxiga 10 mg','diamond',10.9,7.9,4.0,.260),
 'far5': ('Farxiga 5 mg','round',7.1,7.1,3.2,.130),
 'zetia': ('Zetia 10 mg','bevel',8.1,4.1,2.6,.100),
 'zoloft':('Zoloft 50 mg','caplet',10.,4.2,3.4,.15),
 'adderall':('Adderall 10 mg IR','round',9.,9.,3.6,.22),
 'd3':('Vitamin D3','softgel',11.,4.5,4.5,.16),
 'multi':('Men’s multi proxy','caplet',19.,8.,6.,.95),
 'oil':('Fish oil','softgel',25.,8.5,8.5,1.32)}
TIMED=next(c for c in json.loads((ROOT/'checks/config_261229_1649.json').read_text())['configs'] if c['name']=='pause_long')
MODES=('common','rotor','guided','edge')
def model(pill,mode,**change):
    assert mode in MODES
    label,shape,L,W,H,m=DATA[pill]
    # Width across the rotor, length along the shaft, and radial depth.
    if mode=='common':
        span,width,depth=26.5,10.,9.25
    elif mode=='edge' and shape in ('round','diamond'):
        span,width,depth=H+1.05,W+1.15,L+.55
    elif mode=='edge' and shape in ('caplet','bevel'):
        span,width,depth=L+1.25,H+1.05,W+.55
    elif mode=='edge':
        span,width,depth=L+1.35,W+1.6,H+.8
    else:
        span,width,depth=L+1.2,W+1.,H+.48
    lane=min(30.4,span+.45) if mode in ('guided','edge') else 30.4
    c=dict(TIMED,pill=pill,name=mode,label=label,shape=shape,length=L,diameter=W,thickness=H,
        mass=m,step=.00025,ccd=150,iterations=50,fill=30,span=round(span,4),r=round(width/2,4),
        seat=round(22-depth,4),flare_z=round(min(20.05,22-depth+depth*.62),4),flare=.85,
        guide=lane<30.4,lane=round(lane,4),flat=True,body_width=29.6,gap=30.4)
    c.update(change)
    assert c['seat']<c['flare_z']<math.sqrt(484-c['r']**2)
    assert c['span']<=26.6 and c['r']<7 and c['paddle'] is None
    return c

def vertices(c):
    """Symmetric convex shells. Local Y is thickness. Long dimension is local Z."""
    typ=c['shape']
    L,W,H=c['length'],c['diameter'],c['thickness']
    a=np.arange(20)*math.pi/10
    x,z=np.cos(a),np.sin(a)
    if typ in ('hexagon','octagon','square','pentagon','triangle'):
        n=dict(hexagon=6,octagon=8,square=4,pentagon=5,triangle=3)[typ]
        t=(np.arange(n)*2+1)*math.pi/n
        def scale(v):return 2*(v-v.min())/np.ptp(v)-1
        x,z=scale(np.cos(t)),scale(np.sin(t))
    if typ=='diamond':
        gain=(abs(x)**1.32+abs(z)**1.32)**(-1/1.32)
        x,z=x*gain,z*gain
    if typ in ('caplet','bevel','softgel'):
        # Semicircular ends joined by straight sides.
        a=np.linspace(0,math.pi,11)
        x=np.r_[np.cos(a),-np.cos(a)]
        z=np.r_[1-W/L+W/L*np.sin(a),-1+W/L-W/L*np.sin(a)]
    if typ=='capsule':
        out=[]
        for t in np.linspace(-np.pi/2,np.pi/2,13):
            ends=(-1,1) if abs(t)<1e-6 else [np.sign(t)]
            for side in ends:
                for u in a:
                    out.append([W/2*np.cos(u)*np.cos(t),H/2*np.sin(u)*np.cos(t),side*(L-W)/2+W/2*np.sin(t)])
        v=np.unique(np.round(out,9),axis=0)
        assert np.allclose(np.ptp(v,axis=0),[W,H,L])
        return v
    if typ=='flat':layers=[(.92,1.),(1.,.95)]
    elif typ=='bevel':layers=[(.72,1.),(1.,.9)]
    elif typ=='softgel':layers=[(.0,1.),(.46,.888),(.83,.56),(.98,.20)]
    else:layers=[(.55,1.),(.81,.9),(.96,.55)]
    v=[[0,H/2,0],[0,-H/2,0]]
    for height,k in layers:
        for sign in ([1,-1] if height else [1]):
            v.extend(zip(x*W*k/2,np.full(len(x),sign*height*H/2),z*L*k/2))
    v=np.array(v)
    assert np.allclose(np.ptp(v,axis=0),[W,H,L])
    return v
if __name__=='__main__':
    p=ROOT/'checks'/'profiles_261229_2304.json'
    with p.open('x') as f:json.dump([model(p,a) for p in DATA for a in MODES],f,indent=2)
    for p in DATA:print(p,vertices(model(p,'rotor')).shape)
