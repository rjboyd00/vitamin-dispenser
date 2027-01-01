"""Deterministic gravity-only controls using the shape study fixture and torque-limited drive.

Run this file from the project root. The tube check uses one seeded fill per shape.
The two-short-piece challenges are intentionally prepared states, not event rates.
"""
from datetime import datetime
import json
import math

from geometry_261229_2029 import Bottle, Fixture, PILLS, ROOT, design, np, mj
from trials_261229_2030 import Trial


def require(condition, message):
    if not condition:
        raise ValueError(message)


def aligned_pose(c, y=0., z=None):
    # -90° about X aligns local Z with the shaft. The oval's thin local Y is vertical.
    # The disk starts flat, with its face normal along world Z.
    if c['shape'] == 'round':
        q = [1., 0., 0., 0.]
        height = c['length']
    else:
        s = math.sqrt(.5)
        q = [s, -s, 0., 0.]
        height = c.get('thickness', c['diameter'])
    return [0., y, c['seat']+height/2+.15 if z is None else z, *q]


class Bench(Trial):
    """Keep the trial model and torque controller. Disable the shaker exactly."""
    def __init__(self, c, poses):
        super().__init__(c, np.asarray(poses,dtype=float), seed=0)
        self.m.opt.ccd_iterations = 150
        self.prepared_xyz = np.asarray(poses)[:, :3].copy()
        require(self.d.ncon == 0, f'Initial contacts for {c["pill"]}, {c["name"]}, {poses}')

    def shake(self, goal):
        self.m.opt.gravity[:] = [0.,0.,-9810.]

    def weigh(self):
        self.hold(0., .20)
        samples = []
        who = self.m.body('p0').id
        data = np.empty(6)
        for _ in range(100):
            self.advance(0., self.cfg['omega'])
            vertical = 0.
            for index, contact in enumerate(self.d.contact):
                bodies = self.m.geom_bodyid[contact.geom]
                if who not in bodies or contact.efc_address < 0:
                    continue
                mj.mj_contactForce(self.m, self.d, index, data)
                vertical += (1 if bodies[1] == who else -1) * (data[:3] @ contact.frame.reshape(3,3))[2]
            samples.append(vertical*1e-6)
        expected = self.cfg['mass'] * .00981
        mean = float(np.mean(samples))
        error = abs(mean / expected - 1.)
        require(error < .001, f'Weight mismatch for {self.cfg["pill"]}: {mean} versus {expected}')
        return dict(weight_N=expected, mean_reaction_N=mean, relative_error=error,
                    mean_steps=len(samples), min_N=float(min(samples)), max_N=float(max(samples)))

    def turn(self):
        row, = self.run(1)
        return dict(initial_xyz_mm=self.prepared_xyz.round(6).tolist(), initial_contacts=0,
                    status=row['status'], angle_deg=round(math.degrees(self.angle[0]), 4),
                    exits=sorted(map(int,self.departed)), end_xyz_mm=self.s.q[:,:3].round(5).tolist(),
                    max_overlap_mm=row['max_overlap_mm'], opposed_0p5N_ms=row['pinch_ms'],
                    load_margin_mm=row['margin_mm'], axis_error_deg=row['axis_error_deg'])


def check_shape(name):
    c = design(name, 'rails', shake=0., initial=0.)
    b = Bench(c,[aligned_pose(c)])
    height = (c['length'] if name=='disc' else c.get('thickness',c['diameter']))/2
    require(abs(b.s.extent()[0]-height) < 1e-6, f'Wrong vertical extent for {name}')
    weight = b.weigh()
    z = float(b.s.q[0,2])
    require(abs(z-c['seat']-height)<.05, f'Check seat height for {name}')
    outcome = b.turn()
    require(outcome['status']=='complete' and outcome['exits']==[0] and outcome['end_xyz_mm'][0][2]<-32,
            f'Pre-seated test failed for {name}: {outcome}')
    return dict(shape=name, fixture=c['name'], step_s=c['step'], vertical_halfheight_mm=height,
                center_after_settle_mm=z, weight_check=weight, cycle=outcome)


def check_pair(arm, layout):
    c = design('short', arm, shake=0., initial=0.)
    if layout == 'stacked':
        bottom = aligned_pose(c)
        p = [bottom, aligned_pose(c, z=bottom[2]+c['diameter']+.2)]
    else:
        z = 22+c['diameter']/2+.15 if layout == 'above' else None
        p = [aligned_pose(c, y, z) for y in (-5.65,5.65)]
    result = Bench(c,p).turn()
    if arm == 'reference' and layout == 'seated':
        require(result['status']=='complete' and result['exits']==[0,1], 'Lost the two-body exit control')
    return dict(fixture=arm, layout=layout, slot_mm=c['span'], **result)


def check_insertion(name, seed):
    c = design(name, 'rails')
    tube = Bottle(c)
    tube.m.opt.ccd_iterations = 150
    poses = tube.pack(seed)  # pack verifies zero contacts before gravity is applied
    fixture = Fixture(c,len(poses))
    fixture.m.opt.ccd_iterations = 150
    fixture.q[:] = poses
    mj.mj_forward(fixture.m,fixture.d)
    top = float((fixture.q[:,2]+fixture.extent()).max())
    require(top<107.9, f'Truncated body in {name} pack')
    return dict(shape=name, seed=seed, inserted=c['fill'], initial_contacts=0, retained=len(poses),
                highest_point_mm=top, settled_overlap_mm=-min(0.,float(fixture.d.contact.dist.min(initial=0.))))


def run():
    singles = [check_shape(name) for name in PILLS]
    pairs = [check_pair(arm,layout) for arm,layout in [
        ('reference','seated'), ('reference','above'), ('pocket','above'),
        ('reference','stacked'), ('pocket','stacked'), ('rails','stacked')]]
    checks = [check_insertion(name, 1907) for name in PILLS]
    return dict(engine=mj.__version__, numpy=np.__version__,
                protocol='Nominal fixture, gravity, no shaker. Single items settle in the matched pocket with rails. Start at 0 degrees with the matched long dwell, move to 180 degrees, pause 130 ms, then return to 360 degrees. Count each distinct center below z=-32 mm once. Tray retention is not a criterion. Paired starts are deliberate challenges.',
                limits='A prepared start can demonstrate a failure mode. Its frequency in randomly filled bottles requires a different test. Contact forces do not predict shell damage.',
                singly_aligned=singles, short_pair_challenges=pairs, packing=checks)


if __name__=='__main__':
    require(__debug__,'Run without Python optimization to keep the packing assertions active')
    warnings=[]
    original=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        report=run()
    finally:
        mj.set_mju_user_warning(original)
    report.update(warnings=warnings, ccd_iterations=150)
    path=ROOT/'checks'/datetime.now().strftime('controls_%y%m%d_%H%M.json')
    with path.open('x') as f:
        json.dump(report,f,indent=2,allow_nan=False)
    print(path)

