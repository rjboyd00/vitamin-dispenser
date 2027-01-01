"""Stratified sampling from geometry-screened registry rows."""
from palette_261229_2333 import DRUMS,stands,geometry,registry,pick,fit
from orient_261229_2332 import panel
from tilt_261229_2330 import *
from profiles_261229_2304 import vertices
CORE=['R71','U051','A150']
MORE=['U028','U061','U071','A114','A138']
KIT=CORE+MORE
def assigned(dims):
    core=pick(dims,CORE)
    return np.where(core!='',core,pick(dims,MORE))
def convert(r):
    l,w,h=map(float,[r['length'],r['width'],r['thickness']])
    shape={'oblong':'caplet','quadrilateral':'square'}.get(r['shape'],r['shape'])
    if r['form']=='softgel':shape='softgel'
    elif r['form'] in ('hard_capsule','capsule'):shape='capsule'
    # Nominal whole mass proxy scaled by the volume of the enclosing rectangular box.
    factor=.0005 if shape in ('softgel','capsule') else .00085
    return dict(pill='kr'+r['id'],label='Korea '+r['id'],shape=shape,length=l,diameter=w,thickness=h,mass=round(factor*l*w*h,6))
def stratified():
    rows=registry()[1]
    names=assigned(geometry(rows))
    rng=np.random.default_rng(192)
    out={}
    for k in KIT:
        ids=np.flatnonzero(names==k)
        rng.shuffle(ids)
        examples=[];seen=set()
        for i in ids:
            p=convert(rows[i])
            sig=tuple(p[x] for x in ('shape','length','diameter','thickness'))
            if sig in seen:continue
            seen.add(sig)
            examples.append(p)
            if len(examples)==12:break
        assert len(examples)==12
        out[k]=examples
    return out

if __name__=='__main__':
    tests=[]
    for k,g in stratified().items():
        print(k,[p['pill'] for p in g[:4]],flush=True)
        for p in g[:4]:
            cases=[config(p,k,DRUMS[k],a,f) for f in ['shelf','direct'] for a in [0,15]]
            tests.append((cases,range(3301,3305),1))
    run('search',tests)
