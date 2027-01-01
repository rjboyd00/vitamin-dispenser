"""Geometric screen for a closed insert. Distances in mm. No solver or disk writes."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'library'))
from catalog_261231_1610 import Catalog

EPS = 2e-6  # float32 vertex export noise
STOCK = json.loads((ROOT / 'flow/hardware_261231_1614.json').read_text())['stock']


def pieces(role):
    return [np.array(p['vertices']) for p in STOCK if p['role'] == role]


def part(role):
    v, = pieces(role)
    return v


def min_radius(v):
    """Minimum distance to each projected convex bore segment, all outside axis."""
    a = v[:, [0, 2]]
    i, j = np.triu_indices(len(a), 1)
    d = a[j] - a[i]
    t = np.clip(-(a[i] * d).sum(1) / np.maximum((d*d).sum(1), 1e-16), 0, 1)
    return np.linalg.norm(a[i] + t[:, None]*d, axis=1).min()


def main():
    lib = Catalog(extended=True)
    assert len(lib.rows) == 12684
    dims = np.array([np.ptp(lib.vertices(i).astype(float), axis=0)[[2, 0, 1]]
                     for i in range(len(lib.rows))])
    labels = [[r[k + '_mm'] for k in ('length', 'width', 'thickness')] for r in lib.rows]
    assert np.max(np.abs(dims - labels)) < EPS
    L, W, H = dims.T + .50
    disc = part('end_disc_left')
    R, F = disc[:, 2].max(), part('cradle')[:, 2].max()
    span = -2 * disc[:, 1].max()
    width = 2 * part('slot_wall_right')[:, 0].min()
    corner = part('chamfer_right')[:, 0].min()
    sag = R - np.sqrt(R**2 - (W/2)**2)
    ax, wide = L > span + EPS, W > width + EPS
    deep = H + sag > R - F + EPS
    lifted = H + sag + np.maximum(W/2 - corner, 0) > R - F + EPS
    print('Raw limits and row IDs', dims.min(0), dims.max(0), dims.argmax(0))
    print('H24 R, F, L, W, chamfer start', R, F, span, width, corner)
    print('Length, width, radial, any, with chamfer', *map(np.sum,
          [ax, wide, deep, ax | wide | deep, ax | wide | lifted]))
    print('Maximum sag, individual depth, limiting row', sag.max(), (sag+H).max(), (sag+H).argmax())
    print('Feed widths exceeded', [(w, int(sum(W > w + EPS))) for w in [9.75, 12, 14]])
    print('Raw width and thickness under stair gap', (dims[:, 1:] < 2.8 - EPS).sum(0))
    print('Small tablet, row 12118', dims[12118])
    for t in [0, 1]:
        x, z = W/2 + t, H + 2*t
        outer = L.max() + 2*t + 2*np.ptp(disc[:, 1])
        plate_gap = part('end_plate_back')[:, 1].max()*-1 + disc[:, 1].min()
        print('Wall, drum span, inside plate span', t, outer, outer + 2*plate_gap)
        print('R min tailored, R min full box, F max at R22 full box',
              np.hypot(x, F+z).max(), np.hypot(x.max(), F+z.max()),
              np.sqrt(R**2 - x.max()**2) - z.max())
    print('Bore radial gap', min(min_radius(v) for side in ('left', 'right')
          for v in pieces('bore_' + side)) - R)
    for side, x in [('left', -18), ('right', 18)]:
        rail = part('rail_' + side)
        witness = [x, -13.5, 0]
        assert np.all(rail.min(0) < witness) and np.all(witness < rail.max(0))
        assert disc[:, 1].min() < witness[1] < disc[:, 1].max() and abs(x) < R
        print(side, 'rail overlap with disc, mm', rail[:, 1].max() - disc[:, 1].min())


if __name__ == '__main__':
    main()
