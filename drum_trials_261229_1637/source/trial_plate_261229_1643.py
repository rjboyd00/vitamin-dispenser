"""Arrange an exported trial's print folder as one geometry-only 3MF.

Run with Python 3.12, trimesh 5.2.6, numpy, scipy, lxml, and networkx.
Each named mesh stays on its original bed face. The dummy remains separate.
"""
import argparse
from datetime import datetime
from io import BytesIO
from itertools import combinations
import math
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import trimesh as tm


class Plate:
    def __init__(self, folder, gap=5, margin=5):
        self.gap = gap
        self.margin = margin
        self.parts = {}
        for path in sorted((folder/'print').glob('*.stl')):
            name = re.sub(r'_\d{6}_\d{4}$','',path.stem)
            if name in self.parts:
                raise ValueError('Duplicate part '+name)
            self.parts[name] = tm.load_mesh(path)
        if set(self.parts) - {'yoke'} != {
            'left_frame', 'right_frame', 'plinth', 'catch_tray', 'front_plate',
            'rear_plate', 'barrel', 'crank', 'socket', 'thumbwheel'
        }:
            raise ValueError('Expected one set of mechanism parts.')
        self.rectangles = {
            k: tuple(math.ceil(n-.00001) for n in part.extents[:2])
            for k,part in self.parts.items()
        }
        self.boxes = {}

    def fit(self, names, edge):
        if not names:
            return True
        if self.budget <= 0:
            return False
        self.budget -= 1
        width,depth = self.rectangles[names[0]]
        opt = []
        xs = {0} | {b[2]+self.gap for b in self.boxes.values()}
        ys = {0} | {b[3]+self.gap for b in self.boxes.values()}
        for x in xs:
            for y in ys:
                for rotate in [False, True] if width!=depth else [False]:
                    w,h = (depth,width) if rotate else (width,depth)
                    if x+w>edge or y+h>edge:
                        continue
                    if any(min(x+w+self.gap-a, c+self.gap-x, y+h+self.gap-b, d+self.gap-y)>0
                           for a,b,c,d,r in self.boxes.values()):
                        continue
                    opt.append((y+h, x+w, x, y, rotate))
        for top,right,x,y,rotate in sorted(opt):
            self.boxes[names[0]] = (x,y,right,top,rotate)
            if self.fit(names[1:], edge):
                return True
            del self.boxes[names[0]]
        return False

    def arrange(self):
        names = sorted(self.parts,key=lambda name: -math.prod(self.rectangles[name]))
        for edge in range(210,251,5):
            self.budget = 3500
            if self.fit(names,edge):
                break
        else:
            raise ValueError('Rearrange or split the plate.')
        scene = tm.Scene()
        for name,(x,y,_,_,rotate) in self.boxes.items():
            piece = self.parts[name].copy()
            if rotate:
                piece.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[0,0,1]))
            piece.apply_translation(np.array([x+self.margin,y+self.margin,0])-piece.bounds[0])
            scene.add_geometry(piece,geom_name=name,node_name=name)
        return scene

    def export(self, dest):
        scene = self.arrange()
        payload = scene.export(file_type='3mf')
        with ZipFile(BytesIO(payload)) as archive:
            root = ElementTree.fromstring(archive.read('3D/3dmodel.model'))
            if (root.get('unit')!='millimeter' or
                len(root.findall('./{*}build/{*}item'))!=len(self.parts)):
                raise ValueError('Unexpected units or build count')
        saved = tm.load_scene(BytesIO(payload),file_type='3mf')
        if set(saved.geometry)!=set(self.parts):
            raise ValueError('Part names changed on round trip')
        for name,piece in saved.geometry.items():
            if not piece.is_volume or piece.body_count != 1:
                raise ValueError('Invalid solid '+name)
            np.testing.assert_allclose(piece.bounds[0,2],0,atol=1e-5)
            np.testing.assert_allclose(piece.bounds,scene.geometry[name].bounds,atol=1e-5)
            np.testing.assert_allclose(piece.volume,self.parts[name].volume,rtol=1e-5)
        gaps = []
        for a,b in combinations(saved.geometry.values(),2):
            gap = np.maximum(a.bounds[0,:2]-b.bounds[1,:2], b.bounds[0,:2]-a.bounds[1,:2])
            gaps.append(np.linalg.norm(np.maximum(gap,0)))
        if min(gaps)<self.gap-.0001:
            raise ValueError('Part spacing changed')
        with dest.open('xb') as f:
            f.write(payload)
        if dest.read_bytes()!=payload:
            raise IOError('Readback failed')
        print(f'{dest} | {len(self.parts)} parts | minimum box gap {min(gaps):.3f} mm')
        print('Bounds in mm',saved.bounds.round(3),'Overall',saved.extents.round(3))


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    args = ap.parse_args()
    Plate(args.folder).export(args.folder/datetime.now().strftime('plate_%y%m%d_%H%M.3mf'))
