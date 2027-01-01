"""Check named exchange solids, and resolve the intentional contact at the pocket.

Run after the mesh sweep. The capsule and drum turn together through 180 degrees.
Their relative pose is invariant in that interval. On exit the capsule moves out
along the open side of the pocket while the drum is stopped.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path

import cadquery as cq
import trimesh as tm


def check(step, sweep):
    report = json.loads(sweep.read_text())
    assembly = cq.Assembly.load(str(step))
    solids = {name.split('/')[-1]: shape.moved(loc) for shape, name, loc, _ in assembly}
    if len(solids) != report['meshes'] or not all(
            s.isValid() and len(s.Solids()) == 1 for s in solids.values()):
        raise ValueError('Check STEP solid count or validity.')
    scene = tm.load_scene(step.with_suffix('.glb'))
    if set(scene.geometry) != set(solids):
        raise ValueError('Exchange model names disagree.')
    drum, capsule = solids['barrel'], solids['test_capsule']
    home = drum.intersect(capsule).Volume()
    seat = drum.distance(capsule)
    inward = drum.intersect(capsule.translate((0, 0, -.01))).Volume()
    outward = drum.distance(capsule.translate((0, 0, .01)))
    if home > 1e-7 or seat > 1e-6 or inward <= 0 or abs(outward - .01) > 1e-6:
        raise ValueError('Pocket contact differs from expected tangency.')
    # Statically stack a second, parallel dummy on the first, then put the
    # solid rim under it at 90 degrees. This bounds the required upward travel.
    follower = capsule.translate((0, 0, capsule.BoundingBox().zlen))
    rim = drum.rotate((0, 0, 0), (0, 1, 0), 90)
    lift = rim.BoundingBox().zmax - follower.BoundingBox().zmin
    trapped = rim.intersect(follower).Volume()
    raised = rim.intersect(follower.translate((0, 0, lift))).Volume()
    if raised > 1e-6 or report.get('unexpected_mesh_overlaps'):
        raise ValueError('Unexpected interference. Inspect solids and sweep.')
    other = dict(report['positive_intersections'])
    pair = other.pop('barrel vs test_capsule', None)
    if other or (pair and (pair['peak'][2] > .0021 or pair['count'] > 180 // report['increment_deg'] + 1)):
        raise ValueError('Unresolved mesh intersections. Inspect the sweep.')
    return dict(input_step=step.name, mesh_sweep=sweep.name, valid_named_solids=len(solids),
                glb_nodes=len(scene.geometry), poses=report['poses'],
                overlap_at_seat_mm3=home, distance_at_seat_mm=seat,
                inward_0_01_mm_overlap_mm3=inward, outward_0_01_mm_gap_mm=outward,
                raw_mesh_contact=pair,
                result='The exact drum and dummy touch at the seat. The triangulated pair shows a small overlap due to faceting. No other pair exceeded the reporting threshold in the sampled positions.',
                separate_two_dummy_check=dict(
                    assumption='Two parallel dummies stacked on center. At 90 degrees the second must move up or away to clear the drum. Static comparison only.',
                    rim_lift_mm=round(lift,5), stationary_overlap_mm3=trapped, raised_overlap_mm3=raised),
                limits=report['protocol'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('step', type=Path)
    cli.add_argument('sweep', type=Path)
    args = cli.parse_args()
    text = json.dumps(check(args.step, args.sweep), indent=2)
    path = args.sweep.with_name(f"solid_check_{datetime.now():%y%m%d_%H%M}.json")
    with path.open('x') as file:
        file.write(text + '\n')
    print(text)
