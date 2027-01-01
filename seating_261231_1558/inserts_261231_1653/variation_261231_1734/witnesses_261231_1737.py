"""Construct positive two-copy examples at the large closed-box tolerance extreme."""
from itertools import permutations
from functools import lru_cache
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

HALF_TURN = np.diag([-1., -1., 1.])
AIR = .00001


@lru_cache
def samples():
    angles = [[0., 0., 0.]]
    for j in range(3):
        for a in range(-45, 46):
            if a:
                v = [0., 0., 0.]
                v[j] = a
                angles.append(v)
    for z in (0, 4, 9, 15, 22, 30, 36, 45, 55, 60):
        for a in (1, 3, 7, 12, 20, 30):
            for b in (0, 3, 7, 15):
                angles.extend(((a, b, z), (-a, b, z), (b, a, z), (b, -a, z)))
    return Rotation.from_euler('xyz', angles, degrees=True).as_matrix()


def place(v, box, q, n):
    """Check copies directly, independent of how the separating plane was found."""
    R = Rotation.from_quat(q).as_matrix()
    assert abs(np.linalg.det(R)-1) < 1e-10
    def position(points, side):
        free = box - np.ptp(points, axis=0)
        moved = points - .5*(points.min(0)+points.max(0))
        moved += side*np.where(n >= 0, 1, -1)*(.5*free-AIR)
        assert (box/2-abs(moved)).min() > .999*AIR
        return moved
    a, b = position(v@R, -1), position(v@HALF_TURN@R, 1)
    gap = (np.min(b@n)-np.max(a@n))/np.linalg.norm(n)
    assert gap > 1.e-6
    return float(gap)


def find(v, box):
    """Try sampled rotations and separating normals of actual convex facets."""
    normals = ConvexHull(v).equations[:, :3]
    normals = np.unique(np.round(np.vstack([normals, np.eye(3), -np.eye(3)]), 9), axis=0)
    need = (v@normals.T).max(0) - (v@HALF_TURN@normals.T).min(0)
    perm = list(permutations(range(3)))
    for rots in np.array_split(samples(), 6):
        a, b = v@rots, v@HALF_TURN@rots
        center = .5*(a.max(1)+a.min(1)-b.max(1)-b.min(1))
        widths = .5*(np.ptp(a,axis=1)+np.ptp(b,axis=1))
        required = np.maximum(np.ptp(a,axis=1),np.ptp(b,axis=1))
        for order in perm:
            span = box[list(order)]
            ids = np.flatnonzero((span-required > 2*AIR).all(1))
            if not len(ids):
                continue
            n = normals@rots[ids]
            gap = (np.einsum('ijk,ik->ij',abs(n),span-widths[ids]-2*AIR)
                   + np.einsum('ijk,ik->ij',n,center[ids]) - need)
            if gap.max() <= 2.e-6:
                continue
            j,k = np.unravel_index(gap.argmax(),gap.shape)
            permute = np.eye(3)[list(order)]
            permute[0] *= np.linalg.det(permute)
            q = Rotation.from_matrix(rots[ids[j]]@permute).as_quat()
            normal = n[j,k]@permute
            actual = place(v, box, q, normal)
            return {'quaternion_xyzw': q.tolist(), 'normal': normal.tolist(), 'gap_mm': actual}
    return None
