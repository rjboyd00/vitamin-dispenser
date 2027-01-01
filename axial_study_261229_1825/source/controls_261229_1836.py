"""Independent, simple geometries to test contact instrumentation and decision logic."""
from sweep_261229_1833 import SweepRun,blade,case,ROOT,mj,np,math,datetime,json
from comparison_261229_1835 import designs
from pilot_261229_1834 import pilot
from check_261229_1829 import compare,benchmark

def probe(c,loaded):
    # One capsule either in the catch tray or parallel to the axis in the pocket.
    z=17.59 if loaded else -47.65
    init=np.array([[0,0,z,2**(-.5),2**(-.5),0,0.]])
    s=SweepRun(dict(c,shake=0.,initial=0.),0,init)
    s.goal=0.
    if c['blade']:
        m,d=s.moving.m,s.moving.d
        mj.mj_forward(m,d)
        j=m.geom_dataid[s.geom]
        low=m.mesh_vertadr[j]
        verts=m.mesh_vert[low:low+m.mesh_vertnum[j]]@d.geom_xmat[s.geom].reshape(3,3).T+d.geom_xpos[s.geom]
        b=c['blade']
        assert abs(verts[:,2].min()-b['bottom'])<.0001
        assert abs(abs(verts[:,1]).max()-12.25)<.0001
        assert abs((s.sign*verts[:,0]).max()-s.sign*b['home'])<.0001
        assert b['bottom']>22 and b['bottom']>c['seat']+c['diameter']
    status=s.at_inlet()
    e=s.e
    assert not status and not e['blade_contact_ms']
    if c['blade']:assert abs(e['stroke_mm']-abs(s.travel))<.02
    if loaded:
        assert s.seat()['ready']
        assert abs(s.s.q[0,2]-(c['seat']+c['diameter']/2))<.03
        assert not s.partturn(math.pi)
        s.hold(math.pi,.13)
        assert s.departed=={0}
    return dict(name=c['name'],in_pocket=loaded,stroke_mm=float(e['stroke_mm']),
                return_error=float(e['blade_return_mm']),contact_ms=e['blade_contact_ms'],
                outlet_verified=loaded)

def weight_check():
    # With no shaking, the summed vertical contact force on a capsule should equal m*g.
    cfg=case('weight',23.4,shake=0.,initial=0.)
    s=SweepRun(cfg,0,np.array([[0,0,17.59,2**(-.5),2**(-.5),0,0.]]))
    s.hold(0,.1)
    d=s.d
    expected=cfg['mass']*9810*1e-6
    force=np.zeros(6)
    z=0.
    for i,ct in enumerate(d.contact):
        mj.mj_contactForce(s.m,d,i,force)
        assert abs(force[0]-d.efc_force[ct.efc_address])<1e-8
        direction=1 if s.m.geom_bodyid[ct.geom[1]]==4 else -1
        z+=direction*(force[:3]@ct.frame.reshape(3,3))[2]*1e-6
    assert abs(z-expected)<.00001
    return dict(static_reaction_N=float(z),expected_N=expected)

if __name__=='__main__':
    probes=[probe(c,loaded) for c in designs()+[pilot()[9]] for loaded in [False,True]]
    out=dict(weight_check=weight_check(),trials=probes)
    path=ROOT/'checks'/datetime.now().strftime('controls_%y%m%d_%H%M.json')
    with path.open('x') as f:json.dump(out,f,indent=2)
    print(path,out['weight_check'],len(probes))
