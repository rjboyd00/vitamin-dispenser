"""Read named H22 and H24 geometry, then probe the compiled MuJoCo collision surfaces."""
from pathlib import Path
import sys,math,json
from datetime import datetime
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'source'))
from transition_261230_0204 import named,TransferSlide
import numpy as np
import mujoco as mj

def measure(c):
    m=TransferSlide(c,1)
    m.m.geom_group[:]=np.where(m.m.geom_bodyid==0,0,np.where(m.m.geom_bodyid==1,1,2))
    mj.mj_forward(m.m,m.d)
    assert np.allclose(m.m.jnt_axis[0],[0.,1.,0.])
    probes=[]
    def ray(x,y,z,vec,nominal,g=0):
        got=mj.mj_ray(m.m,m.d,np.array([x,y,z],float),np.array(vec,float),np.eye(6,dtype=np.uint8)[g],True,-1,None)
        err=abs(got-nominal)
        assert err<.0002,(c['name'],x,y,z,vec,got,nominal)
        probes.append(err)
    h=c['lane']/2
    shoulder=c['right'][0][0]
    seat,L,lip=c['seat'],c['toe_len'],c['lip_z']
    assert c['gap']==30.4 and c['body_width']==29.6
    def bed(y):
        d=-h-y
        return lip+c['grade']*max(0,d-L)+min(L,d)*c['toe_grade']
    w=c['flat_half']
    b=c['bank']
    for y in [-68,-54,-41,-39,-33,-30.5,-28,-25,-22,-20,-17,-15,-h-.5,-h-.02]:
        z0=bed(y)
        covered=bool(c['roof_path']) and y>=-40
        roof=z0+np.interp(y,*zip(*c['roof_path'])) if covered else 88.
        width=16
        if c['fence'] and y>=-h-c['fence']:
            width=shoulder+c['fence_gap']+5*(-h-y)/c['fence']
        if y>-41:
            for k in (-1,1):
                at=(z0+roof)/2
                run=min(width,w+(at-z0)/b) if b else width
                ray(0,y,at,(k,0,0),run)
        for x in [0.,2.4,4.1,6.1,7.3,9.8,12.1,14.4]:
            floor=z0+b*max(0,x-w)
            if x>=width or floor>=roof-.02:continue
            z=(floor+roof)/2
            ray(x,y,z,(0,0,-1),z-floor)
            if covered:ray(x,y,z,(0,0,1),roof-z)
    ray(0,0,21.5,(0,0,-1),21.5-seat,1)
    for k in (-1,1):
        ray(0,0,23,(k,0,0),shoulder)
        ray(0,0,23,(0,k,0),h)
        ray(0,0,19,(0,k,0),c['span']/2,1)
        ray(0,16*k,5,(0,-k,0),16-c['body_width']/2,1)
        ray(0,0,5,(0,k,0),c['gap']/2)
        ray(0,k*(h+.15),22.3,(0,0,1),.3)
        ray(0,k*(h+.15),22.3,(0,0,-1),.3,1)
        for (x1,z1),(x2,z2) in zip(c['flanks'][1],c['flanks'][1][1:]):
            slope=(x2-x1)/(z2-z1)
            off=x1-slope*z1
            zi=(-slope*off+math.sqrt(484*(1+slope*slope)-off**2))/(1+slope*slope)
            for t in (.01,.4,.98):
                z=z1+t*(min(zi,z2)-z1)
                ray(0,0,z,(k,0,0),off+slope*z,1)
    edge=off+slope*zi
    assert abs(c['cut'][3][1]-seat)<1e-6
    radial=22.5*math.cos((math.acos(7/22.5)+math.acos(shoulder/22.5))/42)-22
    web=math.hypot(shoulder,22.)-22
    assert radial>0 and web>0 and c['lane']>=c['span']
    wing=shoulder+c.get('fence_gap',0.) if c['fence'] else 16.
    total=c['gap_z']
    overlap=max(0.,b*(16-w)-total) if c['roof_path'] else 0.
    return dict(probes=len(probes),max_probe_error_mm=max(probes),mouth=2*edge,mouth_z=zi,
                entry_grade_deg=math.degrees(math.atan(c['grade'])),toe_deg=math.degrees(math.atan(c['toe_grade'])),
                bank_deg=math.degrees(math.atan(b)),lip_fin_half_span=wing,bank_into_fixed_roof_mm=overlap,
                exit_side_width_mm=2*min(wing,(total/b+w) if b and c['roof_path'] else 16),
                nominal_facet_clearance_mm=radial,side_web_clearance_mm=web,drum_ends_mm=(c['gap']-c['body_width'])/2,
                guide_to_pocket_each_mm=h-c['span']/2,guide_underside_clearance_mm=.6,fin_underside_clearance_mm=1. if c['fence'] else None,
                floor_flat=2*c['cut'][4][0],lip_above_drum_mm=lip-22)
def run(k):
    data={}
    for p in ['size00','BA1']:
        if '-L' in k:
            from lip_261230_0205 import shape
            c=shape(p,k)
        else: c=named(p,k)
        result=measure(c)
        print(k,c['drum'],result,flush=True)
        data[c['drum']]=dict(config=c,dimensions=result)
    if '--check-only' not in sys.argv:
        dst=BASE/f"dimensions_{k.lower().replace('-','_')}_{datetime.now():%y%m%d_%H%M}.json"
        with dst.open('x') as out:json.dump(data,out,indent=2)
        print(dst)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k!='--check-only':run(k)
