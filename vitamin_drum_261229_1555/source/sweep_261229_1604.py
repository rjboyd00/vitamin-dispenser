"""Validate manufactured meshes and prescribed single-capsule kinematics. No dynamics."""
import argparse
from pathlib import Path
import json
import math
from itertools import combinations
from collections import defaultdict
from datetime import datetime
from importlib.metadata import version
import trimesh as tm
import numpy as np
from manifold3d import Manifold, Mesh

class Verification:
    def __init__(self, scene):
        self.root=scene.parent.parent
        self.parts={}
        self.motion={}
        self.moves=0
        self.conflicts=defaultdict(list)
        self.unexpected=[]
        self.pair_checks=0
        self.booleans=0
        self.gaps={}
        self.report={}
        for part in json.loads(scene.read_text())['parts']:
            k=part['name']
            m=tm.load_mesh(self.root/part['mesh'])
            assert m.is_volume and m.body_count==1, k
            self.parts[k]=Manifold(Mesh(np.ascontiguousarray(m.vertices,np.float32),np.ascontiguousarray(m.faces,np.uint32)))
            assert self.parts[k].volume()>0, k
            self.motion[k]=part['motion']
            if part['bed']:
                q=tm.load_mesh(self.root/'print'/Path(part['mesh']).name)
                assert q.is_volume and q.body_count==1 and abs(q.bounds[0,2])<.001,k
                assert abs(q.volume/m.volume-1)<.001,k
                self.report[k]=dict(triangles=len(q.faces),cm3=round(q.volume/1000,3),bed_mm=q.extents.round(2).tolist())

    def check(self,deg,drop=0):
        self.moves+=1
        current={}
        dz=3*(math.cos(math.radians(deg+60))-.5)
        for k,a in self.parts.items():
            mode=self.motion[k]
            if mode=='rotate': a=a.rotate((0,deg,0))
            if mode=='lift': a=a.translate((0,0,dz))
            if mode=='pill': a=a.rotate((0,min(deg,180),0)).translate((0,0,-drop))
            current[k]=a
        bounds={k:a.bounding_box() for k,a in current.items()}
        for i,j in combinations(self.parts,2):
            one,two=self.motion[i],self.motion[j]
            if self.moves>1 and (one==two or (drop>0 and 'pill' not in (one,two) and deg==180)):continue
            self.pair_checks+=1
            a,b=bounds[i],bounds[j]
            if any(a[k]>=b[k+3]-1e-6 or b[k]>=a[k+3]-1e-6 for k in range(3)):continue
            self.booleans+=1
            v=(current[i]^current[j]).volume()
            if v>.0001:
                self.conflicts[f'{i} vs {j}'].append([deg,round(drop,2),round(v,6)])
                contact = {i,j} == {'barrel','test_capsule'} and deg <= 180 and drop == 0
                if not contact or v>.0021:
                    self.unexpected.append((i,j,deg,drop,v))
        if not drop or deg>180:
            for i,j in [('barrel','left_frame'),('barrel','right_frame'),('barrel','front_plate'),
                      ('thumbwheel','front_plate'),('crank','rear_plate'),('crank','yoke'),
                      ('yoke','rear_plate'),('yoke','sleeve_1'),('yoke','sleeve_2'),
                      ('yoke','left_frame'),('yoke','washer_2')]:
                key=i+' to '+j
                v=current[i].min_gap(current[j],2)
                self.gaps[key]=min(self.gaps.get(key,2),v)

    def run(self,step=5):
        for deg in range(0,181,step):self.check(deg)
        for delta in np.linspace(.4,30.4,76):self.check(180,delta)
        for deg in range(180+step,361,step):self.check(deg,30.4)
        return dict(versions={x:version(x) for x in ['manifold3d','numpy','trimesh']},
                    meshes=len(self.parts),print_parts=self.report,
                    protocol='One aligned capsule. Positive Y rotation from 0 through 360 deg. At 180 deg, pause drum and lower capsule 30.4 mm in 0.4 mm increments. Return with capsule in tray. Nominal, ideal joints. Excludes pile, additional capsules, friction, wear, compliance and print deviations.',
                    increment_deg=step,poses=self.moves,unique_pose_pair_tests=self.pair_checks,
                    overlapping_bounds_checks=self.booleans,report_threshold_mm3=.0001,
                    selected_minimum_gaps_mm={k:round(v,4) for k,v in self.gaps.items()},
                    requires_solid_check=bool(self.conflicts),
                    unexpected_mesh_overlaps=self.unexpected,
                    positive_intersections={k:dict(count=len(v),peak=max(v,key=lambda a:a[-1])) for k,v in self.conflicts.items()})

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('scene',type=Path)
    ap.add_argument('--step',type=int,choices=[1,2,3,5,10,15],default=1)
    args=ap.parse_args()
    obj=Verification(args.scene)
    results=obj.run(args.step)
    dest=args.scene.parent/f"interference_{datetime.now():%y%m%d_%H%M}.json"
    print(json.dumps(results,indent=2))
    with dest.open('x') as f:json.dump(results,f,indent=2)
    if obj.unexpected:
        raise ValueError('Unexpected intersections. Inspect the sweep.')
    if obj.conflicts:
        print('Pocket contact requires confirmation. Run solid_check with the STEP file and',dest)
