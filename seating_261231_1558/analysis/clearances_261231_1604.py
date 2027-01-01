"""Read only. Verify full support motion and the first six matched starts per arm.
Requires Python 3 and NumPy. Run from any directory, no simulation or compiler needed.
"""
from pathlib import Path
from collections import defaultdict
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT/'input/fresh_261230_1114.json').read_text())['configs']['G140-L04']
STROKE = 3.4
SEEDS = range(155941, 155947)
ARMS = [a + s for a in ('stock', 'ease', 'dip', 'crest') for s in ('', '_fork')]


def box(p):
    """Contain every position, including arbitrary rotor angle and pulse phase."""
    v = np.array(p['vertices'])
    a, b = v.min(axis=0), v.max(axis=0)
    g = p['move']
    if p['rotor']:
        radius = np.max(np.hypot(v[:, 0], v[:, 2]))
        assert radius < 22.00001 and max(abs(a[1]), abs(b[1])) < 14.80001
        a[[0, 2]], b[[0, 2]] = -radius, radius
    elif g in (1, 2, 3, 4):
        d = np.array([0, 2.7, 1.25]) * (1 if g <= 2 else .8)
        a -= d
        b += d
    elif g == 5:
        b[0] += STROKE
    elif g == 6:
        a[0] -= STROKE
    else:
        assert not g
    return a, b


def hardware(parts):
    out = defaultdict(lambda: np.inf)
    supports = [p for p in parts if p['move'] >= 5]
    assert [p['move'] for p in supports] == [5, 6]
    for p in supports:
        a, b = box(p)
        for q in parts:
            if p is q:
                continue
            lo, hi = box(q)
            # Positive gaps between outer bounding boxes certify separation.
            gap = np.linalg.norm(np.maximum(np.maximum(a-hi, lo-b), 0))
            assert gap > 0, (p['role'], q['role'], gap)
            name = ('rotor' if q['rotor'] else 'support' if q['move'] >= 5 else
                    'guide' if q['id'] in (69, 95, 71, 97) else 'other')
            out[name] = min(out[name], gap)
    return {k:round(float(x), 5) for k, x in out.items()}


def check(path, expected):
    with np.load(path, allow_pickle=False) as z:
        parts = str(z['parts'])
        t, slide = z['t'].astype(float), z['slide'].astype(float)
        rows = json.loads(str(z['rows']))
    assert parts == expected
    # The trace has a fixed 5 ms clock. Recover it before subtracting long times.
    times = np.arange(len(t)) * .005
    assert np.max(abs(t[:, 0]-times)) < 2e-6
    bodies = t[:, 2:-8].reshape(len(t), -1, 6)
    assert np.max(abs(t[:, -8:-6]+t[:, -6:-4])) < 1e-5
    assert np.max(abs(t[:, -4:-2]+t[:, -2:])) < 1e-5
    expected_slide = np.zeros_like(times)
    stats = []
    for r in rows:
        name, step = r['design'], r['turn']
        c = CFG[r['pill']]
        radius, half = c['diameter']/2, (c['length']-c['diameter'])/2
        dt = times - r['closure_s']
        angle = np.degrees(t[:, 1]) - 360*(step-1)
        fork = name.endswith('_fork')
        if fork:
            f = np.clip(np.minimum(dt+.16, .32-dt)/.12, 0, 1)
            expected_slide += STROKE * np.sin(np.pi*.5*f)**2
        complete = r['status'] == 'complete'
        if complete:
            ix = np.flatnonzero((dt >= 0) & (angle >= 45))[0]
            x = slice(ix-1, ix+1)
            at45 = np.interp(45, angle[x], dt[x])
            assert r['guard_deg'] >= 45
        else:
            at45 = np.nan
        # Independently test every sampled frame inside the reported stable interval.
        seat = r['seat']
        end = (dt <= 0) & (dt > -.001*r['settled_ms']+1e-8)
        if end.any():
            assert seat >= 0 and r['front_id'] == seat
            b = bodies[end, seat]
            tips = b[:, None, :3] + b[:, None, 3:]*np.array([-half, half])[None, :, None]
            th = t[end, 1:2]
            floor = tips[:, :, 0]*np.sin(th)+tips[:, :, 2]*np.cos(th)-radius-c['seat']
            assert np.all(abs(b[:, 4]) >= np.cos(np.radians(3))-1e-6)
            assert floor.min() >= -.05001 and floor.max() <= .25001
            assert np.max(abs(tips[:, :, 1]))+radius <= c['span']/2+.05001
            assert np.max(np.hypot(tips[:, :, 0], tips[:, :, 2]))+radius < 22.00001
        # Every sampled follower lower bound must be >= the solver's all-step minimum.
        win = (dt >= 0) & (dt <= r['end_s']-r['closure_s']) & (angle < 45)
        q = bodies[win]
        axial = -14.8 - q[:, :, 1] - abs(q[:, :, 4])*half - radius
        vertical = q[:, :, 2]-abs(q[:, :, 5])*half-radius-22
        minimum = np.maximum(axial, vertical)
        minimum[q[:, :, 2] <= -32] = np.inf
        minimum[:, r['front_id']] = np.inf
        assert minimum.min() >= r['clearmin'] - 1e-5
        assert not (r['clearmin'] > .01 and r['other_hit'])
        stats.append((fork, complete, at45, np.interp(.2, dt, angle), end.sum(), win.sum()))
        if fork and not complete:
            # Show intersection at z = 23.05, within the vertical part of each tip.
            for d in (-.16, 0):
                i = np.argmin(abs(dt-d))
                b = bodies[i]
                ids = []
                for j, v in enumerate(b):
                    if abs(v[5]) < 1e-6:
                        continue
                    s = (23.05-v[2])/v[5]
                    x, y = v[:2] + s*v[3:5]
                    if abs(s) <= half and abs(y) <= 12 and abs(x) < 4:
                        ids.append((j, round(float(np.degrees(np.arcsin(abs(v[5])))), 1),
                                    round(float(radius-(5.05-slide[i]+abs(x))), 3)))
                print(path.stem, step, 'ms, (ID, pitch_deg, both-side overlap lower bound mm)',
                      round(float(1000*dt[i]), 2), ids)
            print('peak_N, peak_mm, end_deg', r['support_peak'], r['peak_mm'], r['guard_deg'])
    err = float(np.max(abs(slide-expected_slide)))
    assert err < 1e-5, (path, err)
    return stats, err


def main():
    all_rows, errors, signatures = [], [], defaultdict(set)
    for arm in ARMS:
        for seed in SEEDS:
            f = ROOT/f'traces/screen/{arm}__{seed}.npz'
            with np.load(f, allow_pickle=False) as z:
                signatures[seed].add(json.loads(str(z['pack']))['signature'])
                if seed == SEEDS.start:
                    expected = str(z['parts'])
                    if arm.endswith('_fork'):
                        print(arm, 'continuous hardware clearance lower bounds (mm)', hardware(json.loads(expected)))
            stats, err = check(f, expected)
            all_rows.extend(stats)
            errors.append(err)
    assert all(len(s) == 1 for s in signatures.values())
    a = np.array(all_rows, float)
    ok = (a[:, 0] == 1) & (a[:, 1] == 1)
    print('matched starts, arms, attempted commands', len(signatures), len(ARMS), len(a))
    print('seat frames, guard frames, max slide error mm', *a[:, 4:].sum(axis=0).astype(int), max(errors))
    print('fork complete, stopped', ok.sum(), int(a[:, 0].sum()-ok.sum()))
    print('time to 45 deg ms, min and max', np.round(1000*np.percentile(a[ok, 2], [0, 100]), 3))
    print('angle at release deg, min and max', np.round(np.percentile(a[ok, 3], [0, 100]), 3))


if __name__ == '__main__':
    main()
