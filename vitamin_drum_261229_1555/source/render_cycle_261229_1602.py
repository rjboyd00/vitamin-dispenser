"""Render a slowed demonstration of one cycle from the same assembled meshes as the still.

Requires the still renderer and its dependencies, plus ffmpeg with libx264.
The test capsule starts seated. The release is an illustrative gravity-shaped
path, without contact dynamics. Repeat poses reuse frames during pauses.
"""
import argparse
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import trimesh
from mathutils import Matrix
from render_261229_1556 import Product, Studio, PROJECT, MM, pose, rotate_y


class MovingProduct(Product):
    def mount(self, part, tri):
        model = super().mount(part, tri)
        if model:
            model['motion'] = part['motion']
        return model

    def record_rest_pose(self):
        self.animated = [(obj, obj.matrix_world.copy()) for obj in self.models
                         if obj['motion'] != 'fixed']

    def position(self, angle, drop):
        for obj, base in self.animated:
            if obj['motion'] == 'pill':
                # Rotate with the drum to the outlet, then descend to z = -47.72 mm.
                local = Matrix.Translation((0,0,-30.4 * MM * drop)) @ rotate_y(min(180, angle))
            else:
                local = pose(obj, angle)
            obj.matrix_world = base @ local


def cycle(t):
    def interval(start, finish):
        return min(1, max(0, (t-start)/(finish-start)))

    def ease(f):
        return (1-math.cos(math.pi*f))*.5

    turn = ease(interval(.55,3.15)) + ease(interval(4.45,7.05))
    return 180 * turn, interval(3.35,3.95)**2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--width', type=int, default=1024)
    p.add_argument('--samples', type=int, default=5)
    p.add_argument('--fps', type=int, default=16)
    p.add_argument('--scene', type=Path, default=PROJECT/'checks'/'scene_261229_1555.json')
    p.add_argument('--output', type=Path)
    p.add_argument('--test', action='store_true')
    args = p.parse_args()
    out = args.output or PROJECT/f'drum_cycle_{datetime.now():%y%m%d_%H%M}.mp4'
    if out.exists():
        raise FileExistsError(out)
    specs = json.loads(args.scene.read_text())['parts']
    parts = [(d, trimesh.load_mesh(PROJECT/d['mesh'])) for d in specs if d['name'] != 'bottle']
    studio = Studio(args.width, args.samples, 21)
    left = MovingProduct(parts, True, -19, 0, 1)
    right = MovingProduct(parts, False, 150, 0, .9)
    studio.frame(left, right)
    bpy.context.view_layer.update()
    for model in (left, right):
        model.record_rest_pose()
    s = studio.scene
    s.render.resolution_y += s.render.resolution_y % 2
    s.render.threads = 13
    s.render.use_persistent_data = True
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 2
    s.render.image_settings.compression = 2
    with TemporaryDirectory() as scratch:
        seen = {}
        frames = range(round(7.75 * args.fps))
        if args.test:
            frames = [round(t*args.fps) for t in (0,1.6,2.5,3.15,3.68,4.25,5,7.2)]
        for n, frame in enumerate(frames):
            path = Path(scratch)/f'frame_{n:04d}.png'
            state = cycle(frame/args.fps)
            if state in seen:
                path.hardlink_to(seen[state])
                continue
            for model in (left, right):
                model.position(*state)
            studio.render(path)
            seen[state] = path
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-n', '-framerate', str(args.fps),
                        '-i', str(Path(scratch)/'frame_%04d.png'), '-c:v', 'libx264',
                        '-preset', 'fast', '-crf', '15', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    main()
