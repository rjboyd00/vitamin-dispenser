"""Certify isolated releases above the full saw envelope with supporting planes."""
from pathlib import Path
import csv, hashlib, json, sys
from datetime import datetime
from math import cos, sin, radians, sqrt
import numpy as np
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from matrix_261231_1436 import ISOLATED,POSES,DATA,BASE,singles

HEIGHT=40.4
EXTRA=[(-40,-1,-56),(-75,1,-56),(20,0,-58),(-20,0,-58),
       (50,-1,-58),(-50,1,-58),(65,1,-59),(-65,-1,-59)]
P=6/45.425
H=1.4
RIM=5.03
HALF_GAP=.9
ZAMP=2.4

def check(p):
    # A capsule lies above each convex tooth if entirely above either of its
    # two upper supporting planes. Across teeth use the highest allowed crest,
    # narrowest allowed slot, and steepest allowed bank at every y.
    x,y,z,w,a,b,c=p['q'][0]
    nx,ny,nz=Rotation.from_quat([a,b,c,w]).as_matrix()[:,2]
    assert abs(nz)<1e-12
    r=p['diameter']/2; h=p['length']/2-r
    front=y+abs(ny)*h+r
    back=y-abs(ny)*h-r
    outer=abs(x)+abs(nx)*h+r
    assert -73.2<back and front< -40 and outer<16
    support_z=27.48+P*(front+24.725)+H*(RIM-HALF_GAP)+.4*(16-9.45)
    support_margin=z-r-support_z
    assert support_margin>0 and z+r<45
    def requirement(relief):
        # Sufficient nominal center height, using y offset zero at start.
        A=27.48+P*(y+24.725)+H*(RIM-HALF_GAP)+relief/2+ZAMP
        def bound(k,s):
            return A+k*H*(s*x-RIM)+r*sqrt(1+P*P+(k*H)**2)+h*abs(k*H*s*nx+P*ny-nz)
        return max(min(bound(k,s) for k in (0,1)) for s in (1,-1))
    q6,q72=map(requirement,(6.,7.2))
    assert q6<40 and q72<z
    return dict(pill=p['pill'],pose=p['seed'],yaw=(POSES+EXTRA)[p['seed']][0],
                x=x,y=y,z=z,upper_fixed_clearance=45-z-r,outrigger_margin=support_margin,
                height_bound_6=q6,height_bound_7p2=q72,vertical_margin_6=z-q6,vertical_margin_7p2=z-q72,
                signature=p['signature'])

def example():
    # Eight teeth, staggered by half a pitch. The terminal cap probes a
    # point on the right shoulder at maximum launch height.
    y=-70.15+3.5*45.425/8
    r=8.56/2; h=23.4/2-r
    x=1+h*sin(radians(40)); yc=-56+h*cos(radians(40))
    assert RIM<x<9.45
    bottom=40-sqrt(r*r-(yc-y)**2)
    crest=27.48+P*(y+24.725)+H*(RIM-HALF_GAP)+7.2/2+ZAMP
    assert 0<crest-bottom<.4
    print('Worst-case example x, y, capsule bottom at z=40, tooth crest, vertical overlap',x,y,bottom,crest,crest-bottom)

def main():
    tag=datetime.now().strftime('%y%m%d_%H%M')
    original={(p['pill'],p['seed']):p for p in ISOLATED}
    data={'packs':[],'additional':[],'height_mm':HEIGHT,'poses_deg_mm_mm':POSES+EXTRA}
    checks=[]
    for t in singles(POSES+EXTRA):
        key=t['pill'],t['seed']
        pose=t['q'][0]
        pose[2]=HEIGHT
        if key in original:
            saved=original[key]['q'][0].copy()
            saved[2]=HEIGHT
            assert saved==pose
        # singles() inherits the source bottle's q_before_offset. Replace it
        # with the local coordinates of the actual one-body release.
        local=np.array([pose])
        local[:,:3]-=DATA['configs'][BASE][t['pill']]['offset']
        t['q_before_offset']=local.tolist()
        t['signature']=hashlib.sha256((t['pill']+str(pose)).encode()).hexdigest()
        data['packs' if key in original else 'additional'].append(t)
        checks.append(check(t))
    assert len(data['packs'])==24 and len(data['additional'])==48
    assert len({x['signature'] for x in checks})==len(checks)
    for label in ('height_bound_6','height_bound_7p2','vertical_margin_7p2','upper_fixed_clearance','outrigger_margin'):
        print(label,min(r[label] for r in checks),max(r[label] for r in checks))
    example()
    with (HERE/f'isolated_poses_{tag}.json').open('x') as f:
        json.dump(data,f,allow_nan=False)
    with (HERE/f'isolated_bounds_{tag}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0])
        w.writeheader();w.writerows(checks)
    print('tag',tag)
if __name__=='__main__': main()
