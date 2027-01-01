"""Make a millimeter-scale trial assembly from one simulation configuration.

Run in the project root. The original frame mounting pattern and 3 mm crank
offset stay fixed. Left and right walls are defined by their inner XZ profiles
from z=0 up to z=52. The plate faces along Y are 25.4 mm apart.
"""
from pathlib import Path
from datetime import datetime
from itertools import combinations
import argparse
import json
import math
import re

import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull
import trimesh as tm

from drum_261229_1557 import (
    Demonstrator, block, cam_lift, keyed, profile, rod, rounded, slot, turned,
    vertical, CREAM, NAVY, TEAL, AMBER,
)


def extrude(points, y0=-12.7, y1=12.7):
    return profile([tuple(p) for p in points], y0, y1)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def test_piece(spec):
    """Loose inert dummy with the same ideal external dimensions as the trial."""
    shape, d, length = spec['shape'], spec['diameter'], spec['length']
    if shape == 'capsule':
        require(length >= d, 'Capsule length must be at least the diameter.')
        mesh = tm.creation.capsule(height=length-d,radius=d/2,count=(96,96))
        mesh.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[0,1,0]))
        dimensions = (length,d,d)
    elif shape == 'round':
        mesh = tm.creation.cylinder(radius=d/2,height=length,sections=128)
        dimensions = (d,d,length)
    else:
        mesh = tm.creation.icosphere(subdivisions=4)
        dimensions = (length,d,spec['thickness'])
    mesh.apply_scale(np.asarray(dimensions)/mesh.extents)
    mesh.apply_translation((0,0,-mesh.bounds[0,2]))
    return mesh


def extrude_wall(points, sign):
    require(points[0][1] == 0 and points[-1][1] == 52,
            'Wall profiles must start at z=0 and end at z=52.')
    require(sign * points[0][0] > 0, 'Throat boundaries must straddle the center.')
    # Only the lower outlet and original foot mounting interfaces are fixed.
    outer = [(sign*x, z) for x, z in [
        (32,52), (33,51), (33,-56), (22,-56), (22,-35),
        (18,-31), (7,-31), (7,-12)]]
    if points[0][0] != outer[-1][0]:
        outer.append((points[0][0],-12))
    return extrude(list(points) + outer)


class Trial(Demonstrator):
    def __init__(self, spec):
        self.spec = spec
        self.paddle = spec['paddle']
        self.index_angle = float(spec.get('initial',0))
        self.clearances = {}
        self.envelopes = {}
        if self.paddle:
            xs, zs = np.asarray(self.paddle, dtype=float).T
            self.arm_bounds = min(xs), max(xs), min(zs), max(zs)
            require(-12.7 < spec['paddle_y'] < 12.7, 'Blade must end inside the feed space.')
        super().__init__()

    def build_body(self):
        bore = rod(0,0,22+self.cfg.running,-14,14)
        for name,sign in [('right',1), ('left',-1)]:
            wall = extrude_wall(self.spec[name], sign).cut(bore)
            wall = wall.cut(vertical(sign*26,0,1.32,40,53))
            for y in (-7,7):
                wall = wall.cut(vertical(sign*27.5,y,1.32,-57,-41))
            for x,z in self.ties:
                if x*sign > 0:
                    wall = wall.cut(rod(x,z,1.8,-14,14))
            self.add(name+'_frame',wall,CREAM,'frame',(35*sign,0,0),bed='front')
        plate = extrude([(-33,-26),(-28,-31),(28,-31),(33,-26),(33,48),
                         (29,52),(-29,52),(-33,48)],12.7,16.7)
        for x,z in self.ties:
            plate = plate.cut(rod(x,z,1.8,11,18))
        # Continuous front face matches the simulation boundary.
        front = plate.mirror('XZ').cut(rod(0,0,5.5+self.cfg.journal,-18,-11))
        for angle in range(0,360,90):
            front = front.cut(turned(block(-.9,.9,-17.1,-15.95,19.5,23.2),angle))
        # A triangle identifies the simulated startup position. Trace an
        # increasing angle clockwise when looking directly at the front dial.
        if abs(self.index_angle % 90 - 45) < 36:
            mark = extrude([(0,18.8),(1.7,23.0),(-1.7,23.0)],-17.1,-15.95)
            front = front.cut(turned(mark,self.index_angle))
        self.add('front_plate',front,NAVY,'cover',(0,-33,0),bed='rear')
        rear = plate.cut(rod(0,0,7+self.cfg.journal,11,18))
        if self.paddle:
            x0,x1,z0,z1 = self.arm_bounds
            self.window = (x0-.60,x1+.60,z0-4.5-.60,z1+1.5+.60)
            a,b,c,d = self.window
            require(d<51, 'Leave a top rail on the rear plate.')
            rear = rear.cut(rounded(block(a,b,11,18,c,d),'Y',.48))
            for z in self.guide_z:
                rear = rear.fuse(rod(-14,z,4.5,16.4,26.25))
                rear = rear.cut(rod(-14,z,1.32,13.1,27))
        self.add('rear_plate',rear,CREAM,'cover',(0,29,0),bed='front')

    def build_rotor(self):
        super().build_rotor()
        # A pile of objects is simulated separately. No fixed pill is included.
        del self.parts['test_capsule'], self.parts['barrel']
        r = self.spec['r']
        seat = self.spec['seat']
        z = seat+r
        f = self.spec['flare']
        h = self.spec['flare_z']
        require(r > 0 and 6 < seat < 22 and z <= h <= 23 and f >= 0,
                'Round pocket is incompatible with the shaft or flared entrance.')
        s = self.cfg.key_slack
        rotor = rod(0,0,22,-12.3,12.3).cut(keyed(5.5+s,4.2+s,-13,13))
        path = [(-r,z), (r,z)]
        if h > z and f and h < 23:
            path.append((r,h))
        lip = r+f if h < 23 else r
        path.extend([(lip,23),(-lip,23)])
        if h > z and f and h < 23:
            path.append((-r,h))
        span = self.spec.get('span',24.6)
        require(0 < span <= 24.6, 'Groove span must be in (0, 24.6] mm.')
        # An open groove clears the whole face. A blind groove leaves two
        # equal end walls. Both share the original D-shaped drive bore.
        half = 13 if span == 24.6 else span/2
        pocket = rod(0,z,r,-half,half).fuse(extrude(path,-half,half))
        self.add('barrel',rotor.cut(pocket),TEAL,'drum',(0,-12,0),'rotate','front')
        self.envelopes['barrel'] = rod(0,0,22,-12.3,12.3)

    def build_drive(self):
        super().build_drive()
        del self.parts['yoke']
        if not self.paddle:
            crank, _ = self.parts.pop('crank')
            crank = crank.cut(block(-13,13,26,34,-13,13))
            self.add('crank',crank,AMBER,'drive',(0,52,0),'rotate','front')
            return
        x0,x1,z0,z1 = self.arm_bounds
        yoke = rounded(block(-19,9.5,26.6,31.6,-4.7,7.7),'Y',2.6)
        spine = rounded(block(-19,-9,26.6,31.6,-4.7,max(45.6,z1+.6)),'Y',2.2)
        lug = rounded(block(min(-18,x0-.5),max(-6.6,x1+.5),26.6,31.6,
                            min(39.7,z0-.6),max(45.6,z1+.6)),'Y',1.5)
        yoke = yoke.fuse(spine,lug).clean().cut(slot(-3.35,1.5,2.9,6.7,0,25,33))
        for z in self.guide_z:
            yoke = yoke.cut(slot(-14,z-1.85,2.80,0,6.7,25,33))
        finger = extrude(self.paddle,self.spec['paddle_y'],27.3)
        self.add('yoke',yoke.fuse(finger),AMBER,'agitator',(-14,93,0),'lift','rear')
        # Full vertical sweep of the blade, conservative for nonconvex blades.
        points = np.array([(x,z+u) for u in (-4.5,1.5) for x,z in self.paddle])
        hull = points[ConvexHull(points).vertices]
        self.envelopes['finger'] = extrude(hull.tolist(),self.spec['paddle_y'],27.3)

    def fasteners(self):
        super().fasteners()
        if not self.paddle:
            for i in (1,2):
                for prefix in ('guide_screw','washer','sleeve'):
                    del self.parts[f'{prefix}_{i}']

    def inspect(self):
        # Compare the whole swept volume of each moving surface against the
        # static adjacent solids. The yoke slot and crank phase remain fixed.
        for name,env in self.envelopes.items():
            for fixed in ('left_frame','right_frame','front_plate','rear_plate','socket'):
                dist = env.distance(self.parts[fixed][0])
                key = name+' to '+fixed
                self.clearances[key] = round(dist,4)
                require(dist>.20, f'Inadequate clearance {key} at {dist:.4f} mm.')
        if self.paddle:
            arm = self.parts['yoke'][0]
            for angle in range(0,361,5):
                yoke = arm.translate((0,0,cam_lift(angle)))
                for name in ('rear_plate','crank','sleeve_1','sleeve_2','nut_1','nut_2','nut_3'):
                    part = self.parts[name][0]
                    if name=='crank':
                        part = turned(part,angle)
                    gap = yoke.distance(part)
                    key = 'yoke to '+name
                    self.clearances[key] = round(min(self.clearances.get(key,1e4),gap),5)
                    require(gap>.20, f'Check {key} at {angle} degrees.')
        # Any positive volume in the home pose is an assembly error. Avoid
        # unneeded booleans for pairs whose boxes do not overlap.
        bounds = {}
        for name,(obj,_) in self.parts.items():
            box = obj.BoundingBox()
            bounds[name] = np.array([[box.xmin,box.ymin,box.zmin],
                                     [box.xmax,box.ymax,box.zmax]])
        for i,j in combinations(self.parts,2):
            a,b = bounds[i],bounds[j]
            if np.any(np.minimum(a[1],b[1]) - np.maximum(a[0],b[0]) < 1e-6):
                continue
            overlap = self.parts[i][0].intersect(self.parts[j][0]).Volume()
            require(overlap<1e-5, f'{i} and {j} have {overlap:g} mm³ overlap at home.')

    def write(self, target, tag):
        self.inspect()
        target.mkdir(parents=True,exist_ok=False)
        (target/'print').mkdir()
        assembly = cq.Assembly(name='Feed_trial')
        printed = {}
        for name,(obj,meta) in self.parts.items():
            rgb = bytes.fromhex(meta['color'][1:])
            alpha = .37 if name=='bottle' else 1
            assembly.add(obj,name=name,color=cq.Color(*[n/255 for n in rgb],alpha))
            if not meta['bed']:
                continue
            part = obj
            if meta['bed'] in ('rear','front'):
                angle = 90 if meta['bed']=='front' else -90
                part = part.rotate((0,0,0),(1,0,0),angle)
            bb = part.BoundingBox()
            part = part.translate((-(bb.xmin+bb.xmax)/2,-(bb.ymin+bb.ymax)/2,-bb.zmin))
            path = target/'print'/f'{name}_{tag}.stl'
            self.mesh_out(part,path)
            mesh = tm.load_mesh(path)
            require(mesh.is_volume and mesh.body_count==1 and abs(mesh.bounds[0,2])<1e-4,
                    f'Check saved mesh {name}.')
            require(abs(mesh.volume/obj.Volume()-1)<.004, f'Check mesh volume {name}.')
            printed[name] = dict(bed_mm=mesh.extents.round(3).tolist(),triangles=len(mesh.faces))
        path = target/f'assembly_{tag}.step'
        assembly.export(str(path))
        rebuilt = cq.Assembly.load(str(path))
        bodies = {p.split('/')[-1]: s.moved(loc) for s,p,loc,_ in rebuilt}
        require(set(bodies)==set(self.parts), 'STEP assembly names do not match.')
        for k,b in bodies.items():
            require(len(b.Solids())==1 and b.isValid() and
                    abs(b.Volume()-self.parts[k][0].Volume())<.001,
                    'Reopen STEP and check '+k)
        report = dict(design=self.spec['name'],solid_count=len(bodies),print_parts=printed,
                      startup_angle_deg=self.index_angle, assembly_angle_deg=0,
                      min_gaps_mm=self.clearances,
                      protocol='Exact swept barrel envelope and paddle hull against fixed housing. Rear linkage sampled every five degrees when present. All home pairs checked for overlap above 1e-5 mm³. Saved meshes and STEP solids reopened.',
                      limitations='Nominal fits only. No printed part, assembly procedure, or handling performance has been tested. The bottle is a reference with no positive retention.')
        if 'shape' in self.spec:
            dummy = target/f'inert_dummy_{tag}.stl'
            test_piece(self.spec).export(dummy)
            piece = tm.load_mesh(dummy)
            require(piece.is_volume and piece.body_count == 1 and abs(piece.bounds[0,2]) < .0001,
                    'Inspect test piece mesh.')
            report['inert_dummy_mm'] = piece.extents.round(4).tolist()
        for prefix,obj in [('shape',self.spec),('geometry_checks',report)]:
            with (target/f'{prefix}_{tag}.json').open('x') as f:
                json.dump(obj,f,indent=2)
                f.write('\n')
        print(target, len(bodies), 'solids,',len(printed),'print parts',self.clearances)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('profile',type=Path,help='One trial configuration as a JSON object')
    ap.add_argument('--variant',help='Select one named design from a batch configuration.')
    ap.add_argument('--out',type=Path,default=Path('designs'))
    args = ap.parse_args()
    spec = json.loads(args.profile.read_text())
    if args.variant:
        choices = [design for design in spec['configs'] if design['name']==args.variant]
        require(len(choices)==1,'Expected one matching variant.')
        spec = choices[0]
    slug = re.sub('[^a-z0-9]+','_',spec['name'].lower()).strip('_')
    tag = datetime.now().strftime('%y%m%d_%H%M')
    target = args.out/f'{slug}_{tag}'
    Trial(spec).write(target,tag)


if __name__=='__main__':
    main()
