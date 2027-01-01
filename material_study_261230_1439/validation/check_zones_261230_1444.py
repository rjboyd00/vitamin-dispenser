"""Single-contact regressions. Run from any CWD using Python with scipy and numpy."""
import sys, io, csv, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SRC = HERE.parent/'source'
sys.path.insert(0, str(SRC))
sys.dont_write_bytecode = True
from model_261230_1440 import DATA, Setting, solid, text, damping, stamp

PROBE = r"""
#include "contacts_261230_1440.hpp"
#include <iomanip>
int main(){
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int count;
    cin >> count;
    cout << setprecision(17);
    while(count--){
        ContactModel m;
        m.read(cin);
        cin >> m.theta >> m.omega;
        m.integrate(V{},0.);
        const auto &a=m.b[0];
        cout << a.F.x << " " << a.F.y << " " << a.F.z << " "
             << a.T.x << " " << a.T.y << " " << a.T.z << " " << m.torque;
        for (double f:m.impulse) cout << " " << f;
        cout << endl;
    }
}
"""
# Pick faces by physical role and approximate outward direction.
STATIC = {'approach':(1,[0,.5,1]), 'exit':(2,[0,.5,1]),
          'lip_bridge':(2,[0,0,1]), 'cover':(3,[0,-.5,-1]),
          'throat_end':(4,[0,-1,0]), 'roof':(0,[0,0,-1]),
          'rear_wall':(0,[0,1,0]),'catch_floor':(0,[0,0,1])}
for side, d in [('left',1),('right',-1)]:
    STATIC.update({k+'_'+side:(zone, [d,y,z]) for k,zone,y,z in [
        ('approach_bank',1,.5,1),('exit_bank',2,.5,1),('rail',0,0,0),
        ('throat',5,0,0),('throat_flare',5,0,.75),('throat_land',5,0,0)]})


def facet(s, direction):
    v = np.asarray(s['vertices'])
    h = ConvexHull(v)
    # The exporter keeps the first of rounded coplanar triangles.
    retained = np.unique(h.equations.round(7), axis=0, return_index=True)[1]
    i = retained[np.argmax(h.equations[retained,:3] @ direction)]
    return v[h.simplices[i]].mean(0), h.equations[i,:3]


def targets(g):
    for s in g['static']:
        if s['role'] in STATIC:
            zone, direction = STATIC[s['role']]
            yield s, 'fixed', zone, *facet(s,direction)
    for s in g['rotor']:
        v = np.asarray(s['vertices'])
        d = 1 if s['role'].endswith('left') else -1
        if s['role']=='cradle':
            yield s,'seat',6,[0,0,v[:,2].max()],[0,0,1]
            out = [0,0,-1]
        elif 'end_disc' in s['role']:
            # Project onto the actual disc face. Its imported normal is off axis by ~2e-10 rad.
            for sign, face, zone in [(d,'inner_end',7), (-d,'outer_end',8)]:
                q, n = facet(s,[0,sign,0])
                p = np.array([0.,0.,17.])
                yield s,face,zone,p+n*np.dot(q-p,n),n
            out = [0,0,1]
        else:
            yield s,'pocket',7,*facet(s,[d,0,0])
            out = [-d,0,1]
        yield s,'periphery',8,*facet(s,out)
    yield None,'pair',0,[0,0,0],[0,0,1]


def contact(c, blob, p, n, rotor, theta, zone, chosen):
    """Normal at the capsule tip. The normal force has no lever arm on the capsule."""
    setting = Setting(zones=chosen,pad_k=4000,pad_mu=.6,pad_rr=.016,pad_e=.4)
    R = Rotation.from_euler('y',theta)
    n, p = R.apply(n), R.apply(p)
    t = np.cross(n,np.eye(3)[np.argmin(abs(n))])
    t /= np.linalg.norm(t)
    pair = blob is None
    overlap = .002
    x = p + n*(c['length']/2-overlap*(.5 if pair else 1))
    hit = p if pair else p-n*.5*overlap
    arm = hit-x
    w = np.array([0., 2.1 if rotor and theta else 0.,0.])
    spin = w + 2*t
    v = -200*n+2000*t + np.cross(w,hit) - np.cross(spin,arm)
    record = setting.header(c,2 if pair else 1) + text([*x,*n,*v,*spin])
    record += text([*(-x),*n,0,0,0,0,0,0])+text([0]) if pair else text([1])+blob
    record += setting.laws()+text([theta,w[1]])

    kn,e,mu,rr = (4e6,.4,.60,.016) if str(zone) in chosen else (8e6,.65,.30,.008)
    inv = (2 if pair else 1)/c['mass']
    if rotor:
        inv += np.cross(hit,n)[1]**2/11500
    scale = np.sqrt(kn/inv)
    fn = kn*overlap+400*damping(e)*scale
    dt = 25e-6
    assert 2000*(.18*scale+dt*2*kn/7) > mu*fn
    force = fn*(n-mu*t)
    rolling = -rr*fn*c['diameter']/(4 if pair else 2) * t*2/np.hypot(2,.1)
    torque = np.cross(arm,force)+rolling
    reaction = -(np.cross(hit,force)+rolling)[1] if rotor else 0
    impulse = np.zeros(9)
    if not pair:
        impulse[zone] = fn*dt*1e-6
    return record, np.r_[force,torque,reaction,impulse]


def main():
    inputs, specs, expected = [], [], []
    for design in ('G140','G140-L04'):
        for pill in ('BA1','size00'):
            c = DATA['configs'][design][pill]
            drum = c['drum']
            g = DATA['geometries'][design][drum]
            for s,face,zone,p,n in targets(g):
                rotor = zone >= 6
                blob = solid(s['vertices'],int(rotor),s['id']) if s else None
                for angle in ([0,.77,-1.43,np.pi] if rotor else [0]):
                    for chosen in ['','1','2','3','4','5','6','7','8','12345678']:
                        record, ref = contact(c,blob,p,n,rotor,angle,zone,chosen)
                        inputs.append(record)
                        expected.append(ref)
                        specs.append((design,drum,s['id'] if s else -1,s['role'] if s else 'pair',
                                      face,angle,zone,chosen,*p,*n))
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        exe = Path(temp)/'probe'
        subprocess.run(['c++','-std=c++17','-O2','-I',str(SRC),'-x','c++','-','-o',str(exe)],
                       input=PROBE,text=True,check=True)
        data = subprocess.run([str(exe)],input=text([len(inputs)])+''.join(inputs),
                              text=True,check=True,stdout=subprocess.PIPE)
    measured = np.loadtxt(io.StringIO(data.stdout))
    assert measured.shape == np.shape(expected)
    rows = []
    failures = []
    for i,(a,b,spec) in enumerate(zip(measured,expected,specs)):
        eff = str(spec[6]) in spec[7]
        changed = not np.array_equal(a,measured[i-i%10])
        err = abs(a-b)
        okay = (changed == eff and np.allclose(a[:7],b[:7],atol=2e-6,rtol=1e-8)
                and np.allclose(a[7:],b[7:],atol=1e-15,rtol=1e-8))
        if not okay:
            failures.append((spec[:8],err.max(),a[7:].argmax()))
        rows.append((*spec,changed,int(a[7:].argmax()) if a[7:].sum() else -1,
                     err[:3].max()*1e-6,err[3:7].max()*1e-6,err[7:].max(),okay))
    print(len(rows),'probes,',len(failures),'failures',failures[:6])
    if failures:
        raise RuntimeError('Contact regression failure')
    path = HERE/('zone_probes_'+stamp()+'.csv')
    with path.open('x') as f:
        out = csv.writer(f)
        out.writerow('design drum id role face theta_rad zone patch x_mm y_mm z_mm nx ny nz changed measured_zone max_error_N max_error_Nmm max_error_Ns passed'.split())
        out.writerows(rows)
    print(path)

if __name__=='__main__':
    main()
