"""Single tablet entering the flare already upright. Only replace its launch pose."""
from triangles_270101_0203 import *

LEAN_DEG = {681: 0., 682: -6., 683: 6.}
SEAM_GAP = .15
FLOOR_GAP = .04


def _place(q):
    """The feeder mesh axes are width, thickness, length. Put the long edge down."""
    assert q.n == 1 and q.load == 'solo'
    a = np.radians(LEAN_DEG[q.rep])
    c, s = np.cos(a), np.sin(a)
    rot = np.array([[-s, -c, 0.], [0., 0., 1.], [-c, s, 0.]])
    mesh = q.feed.vs[0]
    assert abs(np.ptp(mesh[:, 2]) - q.pocket.nom_l) < .001
    assert abs(np.ptp(mesh[:, 1]) - q.pocket.nom_h) < .001
    pts = mesh @ rot.T
    lo, hi = pts.min(0), pts.max(0)
    p = np.array([-.5*(lo[0]+hi[0]), SEAM_GAP-lo[1], FLOOR_GAP-lo[2]])
    pose = np.empty((1, 7))
    pose[0, :3] = native.SEAM + native.TILT.T @ p
    mj.mju_mat2Quat(pose[0, 3:], (native.TILT.T @ rot).ravel())
    assert np.allclose(native.TILT @ native.plan.rotation(pose[0, 3:]), rot)
    q.q = pose
    q.switch(True, True, True)  # Restore each design's actual masks, including a missing roller.
    q.reset()
    q.data.qpos[1] = 1.25*np.cos(np.deg2rad(115.))
    q.data.qpos[3] = -q.data.qpos[1]
    mj.mj_forward(q.model, q.data)
    assert np.allclose(q.data.xpos[-1], pose[0, :3])
    assert q.model.geom('geom0').id == q.model.ngeom - 1
    assert tuple(q.model.geom('roller').contype) == (q.collision[-1][0],)
    return [(q.model.geom(int(g)).name, float(t.dist))
            for t in q.data.contact for g in t.geom if g != q.model.ngeom-1]


def clearance(job, arms):
    """Screen the common pose against every design before any dynamics."""
    i, rep, us = job
    collisions, poses, depths = [], set(), [0.]
    for arm in arms:
        q = relabel(getrig(arm, AXES[0], i, 'solo', rep, us))
        for geom, depth in _place(q):
            collisions.append(arm.name + '/' + geom)
            depths.append(depth)
        poses.add(hashlib.sha256(q.q.tobytes()).hexdigest()[:12])
    assert len(poses) == 1
    return [dict(case=i, rep=rep, us=us, lean_deg=LEAN_DEG[rep], pose=poses.pop(),
                 admissible=int(not collisions), conflict='|'.join(collisions), overlap_mm=-min(depths))]


class _Approach:
    """Delegate to the actual design while intercepting its local layout callback."""
    def __init__(self, arm):
        self.arm = arm

    def __getattr__(self, key):
        return getattr(self.arm, key)

    def simulate(self, q, load, stress):
        def place(setting, level):
            conflict = _place(q)
            assert not conflict, (q.tag, self.name, conflict)
            q.validate()
        q.layout_for = place
        return self.arm.simulate(q, load, stress)


def approach(job, arms):
    """One original sensor-enabled trial per arm on the same centered upright pose."""
    i, rep, us = job
    out = []
    for arm in arms:
        assert not isinstance(arm, (Relief, Rim))  # These use special scoring in play().
        rows, traces, q = trial(_Approach(arm), (i, 'solo', rep, us))
        (row,), (trace,), ((h, c, samples),) = rows, traces, q.frames
        assert np.allclose(trace[0, 0, 9:12], q.q[0, :3], atol=1.e-5, rtol=0.)
        assert abs(trace[0, 0, 4] + q.D - SEAM_GAP) < 2.e-4
        assert abs(trace[0, 0, 6] - FLOOR_GAP) < 2.e-4
        row.update(lean_deg=LEAN_DEG[rep], seam_mm=SEAM_GAP, floor_mm=FLOOR_GAP,
                   initial_contacts=0, before_motor=int(np.any(trace[:800, 0, 5] >= 0.)),
                   sensor_config=hashlib.sha256(c.tobytes()+samples.tobytes()).hexdigest()[:20],
                   samples=int((h[:,1,0]>=0).sum()))
        out.append(row)
    for key in ('pose','unit','sensor_config'):
        assert len({r[key] for r in out}) == 1
    return out
