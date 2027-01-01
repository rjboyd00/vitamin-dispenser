"""Replay only the original 120 starts. No control action and no added contact geometry."""
from pathlib import Path
import os, sys, math, json, csv
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[name] = '1'
sys.path.insert(0, str(ROOT / 'source'))
from active_261230_0134 import ActiveTrial, one, orientations, mj, np

ARCHIVE = ('screen_261230_0134', 'stops_261230_0135')
TEST = ('still.free', 'rake.free', 'rake.finger', 'rake.brake')
BEAMS = np.array([[0., -7.5, 18.], [0., 7.5, 18.]])
KEY = ('pill', 'design', 'seed', 'turn')

class OpticalTrial(ActiveTrial):
    def radial(self):
        row = super().radial()
        fields = ('minus', 'plus', 'both', 'minus_chord_mm', 'plus_chord_mm',
                  'common_blocker', 'load_angle_deg', 'sample_s')
        if not self.reached:
            row.update(dict.fromkeys(fields, ''))
            return row
        c = self.cfg
        assert c['flanks'][1][1][1] < 18 < c['flare_z'] and c['span']/2 > 7.5
        assert c['motion']=='fixed' and c['tilt']==0
        extent = self.chords(c['r'])
        hits = extent > 0
        minus, plus = hits.any(axis=1)
        # No pill identity, seat calculation, or future status enters this rule.
        allow = minus and plus
        row.update(dict(zip(fields, (int(minus), int(plus), int(allow),
                    *np.round(extent.max(axis=1), 6), int(hits.all(axis=0).any()),
                    round(math.degrees(math.remainder(self.angle[0], math.tau)), 6),
                    round(self.d.time, 6)))))
        return row

    def chords(self, half):
        """Clip x in [-half,half] against every face of every compiled convex pill mesh."""
        m = self.m
        mesh = m.mesh('tablet').id
        k, n = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
        verts = m.mesh_vert[k:k+n].astype(float)
        k, n = m.mesh_faceadr[mesh], m.mesh_facenum[mesh]
        faces = verts[m.mesh_face[k:k+n]]
        a, b, d = faces.transpose(1, 0, 2)
        normals = np.cross(b-a, d-a)
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        offsets = (normals*a).sum(axis=1)
        assert np.all(offsets>0) and (verts@normals.T-offsets).max() < 1e-5
        # qpos is the actual end-of-step state. geom_xpos can lag by one timestep.
        q = self.s.q
        body = orientations(q)
        g = self.s.pill_geom
        assert np.all(m.geom_dataid[g:] == mesh)
        origin = q[:, :3] + np.einsum('ijk,ik->ij', body, m.geom_pos[g:])
        rot = body @ orientations(np.column_stack([m.geom_pos[g:],m.geom_quat[g:]]))
        local = np.einsum('bij,ijk->bik', BEAMS[:,None,:]-origin, rot)
        slack = offsets-local@normals.T
        slope = rot[:,0,:]@normals.T
        parallel = abs(slope)<1e-12
        cross = slack/np.where(parallel, 1, slope)
        lo = np.where(slope < -1e-12, cross, -half).max(axis=2)
        hi = np.where(slope > 1e-12, cross, half).min(axis=2)
        chords = np.where((parallel & (slack<0)).any(axis=2), 0., np.maximum(hi-lo, 0.))
        # Independent infinite-X check. Projected vertices surround a beam in YZ
        # iff they fit in no open half-plane through it.
        world = verts@rot.transpose(0,2,1) + origin[:,None,:]
        delta = world[None,:,:,1:] - BEAMS[:,None,None,1:]
        az = np.sort(np.arctan2(delta[...,1], delta[...,0]), axis=2)
        gaps = np.diff(az, axis=2, append=az[:,:,:1]+math.tau)
        assert np.array_equal(chords>0, gaps.max(axis=2)<=math.pi)
        return chords

def key(row):
    return tuple(str(row[k]) for k in KEY)

def archive():
    jobs, original = [], {}
    for folder in ARCHIVE:
        root = ROOT/'results'/folder
        spec = json.loads(next(root.glob('config_*.json')).read_text())
        assert (spec['engine'], spec['numpy'], spec['python']) == (mj.__version__, np.__version__, sys.version.split()[0])
        assert (spec['pack_mu'], spec['pack_step'], spec['turns']) == (.3,.00025,2)
        for c in spec['configs']:
            if c['name'] in TEST:
                jobs.extend((c, seed, 2, OpticalTrial) for seed in spec['seeds'])
        with next(root.glob('cycles_*.csv')).open() as f:
            for row in csv.DictReader(f):
                if row['design'] in TEST:
                    assert key(row) not in original
                    original[key(row)] = row
    assert len(jobs)==120 and all(sum(c['name']==name for c,*_ in jobs)==30 for name in TEST)
    return jobs, original

def main():
    stamp = datetime.now().strftime('%y%m%d_%H%M')
    jobs, orig = archive()
    print('Replaying',len(jobs),'starts, expecting',len(orig),'turns', flush=True)
    columns = KEY + ('at_top','sample_s','load_angle_deg','minus','plus','both','minus_chord_mm',
            'plus_chord_mm','common_blocker','seated','seat_count','margin_mm','status',
            'drops','dwell_pinch_ms','pinch_ms','clean')
    start = monotonic()
    results = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,seq in enumerate(pool.map(one, jobs), 1):
            for row in seq:
                saved = orig.pop(key(row))
                changes = {k:(v,row[k]) for k,v in saved.items() if v!=str(row[k])}
                assert not changes, (key(row), changes)
                row['clean']=int(row['status']=='complete' and row['drops']==1 and row['pinch_ms']<10)
                results.append({k:row[k] for k in columns})
            if i%10==0:print(i, len(results), 'turns,', round(monotonic()-start, 1),'s',flush=True)
    assert not orig
    output = HERE/f'beam_trials_{stamp}.csv'
    with output.open('x', newline='') as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(results)
    print('All original fields matched', output, flush=True)

if __name__=='__main__':
    main()
