"""Cross-check analytic sweep against actual model coordinates without a dynamic run."""
from rotary_261230_0144 import *

def verify(c):
    wheel=RotaryWheel(c,1)
    m,d=wheel.m,wheel.d
    hulls=[]
    for j,lobe in enumerate(c['lobes']):
        g=m.geom('lobe'+str(j)).id
        assert m.geom_bodyid[g]==2 and m.geom_type[g]==mj.mjtGeom.mjGEOM_CAPSULE
        r,h=m.geom_size[g,:2]
        mat=np.empty(9)
        mj.mju_quat2Mat(mat,m.geom_quat[g])
        tips=m.geom_pos[g]+h*np.array([[-1.],[1.]])*mat.reshape(3,3)[:,2]
        hulls.append((tips,r))
    # Signed distance to the infinite sloping wall. Its segment spans z=37 to 52.
    slope=(16-c['right'][0][0])/15
    nx,nz=np.array([1.,slope])/math.hypot(1,slope)
    normal=np.array([nx,0,nz])
    wall=np.array([c['left'][1][0],0,37.])
    bound=envelope(c)
    maxerr=0.
    for theta in np.linspace(0,TAU,1441):
        d.qpos[1]=theta
        mj.mj_kinematics(m,d)
        errors=[]
        for local,r in hulls:
            ends=local@d.xmat[2].reshape(3,3).T+d.xpos[2]
            assert np.min(ends[:,2])-r>=bound['zmin']-1e-5
            assert np.max(ends[:,2])+r<=bound['zmax']+1e-5
            assert np.max(abs(ends[:,1]))+r<=bound['axial_halfwidth_mm']+1e-5
            assert np.min(np.linalg.norm(ends[:,[0,2]],axis=1))-r-22>=bound['drum_mm']-1e-5
            errors.append(-r-((ends-wall)@normal).max())
        maxerr=max(maxerr,abs(min(errors)-clearance(c,theta)))
    assert maxerr<1e-5
    return dict(model=c['drum'],shape=c['name'],steps=1441,max_lobe_gap_error_mm=maxerr,**bound)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    spec=json.loads(next(folder.glob('config*.json')).read_text())
    cases={(c['drum'],c['name']):c for c in spec['configs']}
    checks=[verify(c) for c in cases.values()]
    print([(v['model'],v['shape'],v['max_lobe_gap_error_mm']) for v in checks])
    out=folder/f"sweep_{datetime.now():%y%m%d_%H%M}.json"
    with out.open('x') as h:json.dump(checks,h,indent=2)
