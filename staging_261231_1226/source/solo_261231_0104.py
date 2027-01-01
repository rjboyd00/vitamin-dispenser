"""Single H24 release with no pile pressure. A completion needs an actual exit by command one."""
from caps_261231_0104 import *
from metrics_261231_0102 import *
import hashlib
PATHS=[REF]
for rise in (3,6,11):
    for rate in (10,13):
        for ph in (1,-1):
            for skew in (-45,0,45):
                PATHS.append(rail(f'cam_{rise}_{rate}_{ph}_{skew}',phase=ph,hz=rate,delay=skew,rise=rise))
    for kind in ('saw','tent','reverse','early','late'):
        for ph in (1,-1):
            PATHS.append(shaped(f'wide_{kind}_{rise}_{ph}',Cap(kind,outer=13.5),rise=rise,phase=ph))
UNIQUE=list(dict.fromkeys(DRIVE+STEP+BACK+CONTOUR+PATHS))
def singles(poses):
    ps=[]
    for p in LARGE[:6]:
        for j,(yaw,x,y) in enumerate(poses):
            axis=Rotation.from_euler('zx',[0,-90],degrees=True)
            q=(Rotation.from_euler('z',-yaw,degrees=True)*axis).as_quat()
            state=[x,y,41,q[3],*q[:3]]
            assert np.allclose(Rotation.from_quat(q).as_matrix()[:,2], [np.sin(np.deg2rad(yaw)),np.cos(np.deg2rad(yaw)),0],atol=1e-9)
            ps.append(dict(p,q=[state],seed=j,signature=hashlib.sha256((p['pill']+str(state)).encode()).hexdigest()))
    return ps
POSES=[(0,0,-56),(40,1,-56),(75,-1,-56),(90,0,-60)]
if __name__=='__main__':
    print(len(UNIQUE),'designs')
    batch('single',jobs(UNIQUE,singles(POSES),OFF,25,1),workers=11)
