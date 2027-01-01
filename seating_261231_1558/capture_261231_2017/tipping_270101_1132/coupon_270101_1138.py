"""Build the 9013 / 681 static contact coupon. Launch in the capture folder with CadQuery."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE.parent
STAMP = '270101_1138'


def extract():
    from deflector_270101_1136 import getrig, passive, readmesh, AXES, ET
    from approach_270101_1135 import _place, native
    catalog = {}
    for spec in passive:
        q = getrig(spec, AXES[0], 9013, 'solo', 681, 125)
        assert not _place(q)
        doc = ET.fromstring(q.xml)
        names = ['track'] + [f'guide_{k}{s}' for s in [-1, 1] for k in ('cut', 'flare', 'neck')]
        data = {name:readmesh(doc, name)[1].tolist() for name in names}
        if catalog:
            assert data == catalog['channel']
        else:
            R = native.TILT @ native.plan.rotation(q.q[0, 3:])
            p = native.TILT @ (q.q[0,:3] - native.SEAM) - [0., q.D, 0.]
            catalog = dict(channel=data, blank=(q.feed.vs[0] @ R.T+p).tolist(),
                           visors={}, D=q.D, width=q.pocket.W, mass_g=float(q.model.body_mass[-1]))
        if spec.hand:
            catalog['visors'][spec.name] = readmesh(doc, 'visor12')[1].tolist()
    print(json.dumps(catalog))


def geometry():
    where = ['tipping_270101_1132', 'restore_270101_1132/guide_270101_0147',
             'restore_270101_1132/junction_270101_0121', 'lead_270101_0052',
             'guide_270101_0024', 'comb_261231_2350', 'crank_261231_2320',
             'follower_261231_2247', 'start_261231_2229', 'orient_261231_2202',
             'loads_261231_2125', 'actuation_261231_2058', '../discharge_261231_1933', '.']
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(where), OPENBLAS_NUM_THREADS='1')
    py = CAP.parent.parent / 'drum_trials_261229_1637/.venv/bin/python'
    return json.loads(subprocess.check_output([str(py), '-B', str(Path(__file__).resolve()), '--extract'],
                                             env=env, cwd=CAP))


if __name__ == '__main__' and '--extract' in sys.argv:
    extract()
    sys.exit()

import numpy as np
import cadquery as cq
import trimesh
from scipy.spatial import ConvexHull


def solid(vertices):
    pts = np.asarray(vertices, dtype=float)
    hull = ConvexHull(pts)
    faces = []
    for ix, plane in zip(hull.simplices, hull.equations, strict=True):
        xyz = pts[ix]
        u, v, w = xyz
        if np.dot(np.cross(v-u, w-u), plane[:3]) < 0:
            xyz = xyz[::-1]
        wire = cq.Wire.makePolygon([cq.Vector(*p) for p in xyz], close=True)
        faces.append(cq.Face.makeFromWires(wire))
    obj = cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
    assert obj.isValid() and abs(obj.Volume()-hull.volume) < 1.e-4
    return obj


def export(part):
    assert part.isValid() and len(part.Solids()) == 1
    vertices, faces = part.tessellate(.002, .05)
    v = np.array([p.toTuple() for p in vertices])
    mesh = trimesh.Trimesh(v, faces, process=True)
    raw = mesh.export(file_type='stl')
    read = trimesh.load(io.BytesIO(raw), file_type='stl')
    assert read.is_volume and read.is_watertight and read.is_winding_consistent
    assert read.body_count == 1 and (read.area_faces > 1.e-9).all()
    assert abs(read.volume / part.Volume() - 1.) < 1.e-5
    assert np.max(abs(read.bounds - [v.min(0), v.max(0)])) < 1.e-5
    return raw, dict(volume_mm3=float(read.volume), bounds_mm=read.bounds.tolist(),
                     extents_mm=read.extents.tolist(), triangles=len(read.faces),
                     watertight=True, consistent_winding=True, bodies=1)


def make(data):
    src = {k:solid(a) for k,a in data['channel'].items()}
    vis = {k:solid(a) for k,a in data['visors'].items()}
    walls = {name:src[f'guide_cut{s}'].fuse(src[f'guide_flare{s}'],src[f'guide_neck{s}']).clean()
             for name,s in [('left',-1), ('right',1)]}
    track = src['track']
    channel = track.fuse(*walls.values()).clean()
    # Split the two walls at the exact plane of the sliding contact face.
    p = np.array(data['visors']['roof'])
    y0, y1 = min(p[:,1]), max(p[:,1])
    z0, z1 = [min(p[p[:,1]==y,2]) for y in [y0,y1]]
    slope = (z1-z0)/(y1-y0)
    divider = solid([(x,y,z) for x in [-30,30] for y in [-90,2]
                     for z in [z0+slope*(y-y0),30]])
    base = channel.cut(divider).clean()
    upper = {k:w.intersect(divider).clean() for k,w in walls.items()}
    parts = dict(base=base, plain_left=upper['left'], plain_right=upper['right'],
                 blank=solid(data['blank']))
    for side in ('left','right'):
        parts['visor_'+side] = upper[side].fuse(vis[side]).clean()
    parts['visor_roof'] = vis['roof'].fuse(*upper.values()).clean()
    checks = dict(units='mm', model=9013, rep=681, seam_y=-data['D'], exit_y=-.15,
                  exit_width=data['width'], visor_ends=[[y0,z0],[y1,z1]],
                  underside_degrees=float(np.degrees(np.arctan(slope))), nominal_tilt_deg=23,
                  reference_mass_g=data['mass_g'], assemblies={}, parts={})
    plans = dict(bare=['plain_left','plain_right'], left=['visor_left','plain_right'],
                 right=['plain_left','visor_right'], roof=['visor_roof'])
    for key, caps in plans.items():
        design = channel if key=='bare' else channel.fuse(vis[key]).clean()
        assembly = base.fuse(*(parts[k] for k in caps)).clean()
        assert assembly.isValid() and len(assembly.Solids())==1
        error = assembly.cut(design).Volume() + design.cut(assembly).Volume()
        overlap = base.Volume()+sum(parts[k].Volume() for k in caps)-assembly.Volume()
        tablet = assembly.intersect(parts['blank']).Volume()
        assert abs(error) < 1.e-4 and abs(overlap) < 1.e-4 and abs(tablet) < 1.e-6
        checks['assemblies'][key] = dict(pieces=['base',*caps], symmetric_difference_mm3=error,
                                         overlap_mm3=overlap, launch_overlap_mm3=tablet)
    files = {}
    for name, part in parts.items():
        filename = 'coupon_'+name+'_'+STAMP+'.stl'
        files[filename], checks['parts'][name] = export(part)
    files['validation_'+STAMP+'.json'] = json.dumps(checks, indent=2).encode()
    files['contact_geometry_'+STAMP+'.json'] = json.dumps(data, indent=2).encode()
    for name, raw in files.items():
        path = HERE / name
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(raw)
        assert path.read_bytes() == raw, name
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    make(json.loads((HERE / ('contact_geometry_'+STAMP+'.json')).read_text())
         if '--archived' in sys.argv else geometry())
