"""Parametric manual demonstrator, mm. Positive Y is the rear. Run in a fresh folder."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import argparse
import json
import math
import cadquery as cq
import numpy as np
import trimesh as tm

V = cq.Vector
NAVY, TEAL, AMBER, CREAM = '#284054', '#008D83', '#F19829', '#EAE8DD'
DARK, METAL, RED = '#172F40', '#99A9B6', '#ED5941'

def block(x1, x2, y1, y2, z1, z2):
    return cq.Solid.makeBox(x2-x1, y2-y1, z2-z1, V(x1,y1,z1))

def rod(x, z, r, y1, y2):
    return cq.Solid.makeCylinder(r,y2-y1,V(x,y1,z),V(0,1,0))

def vertical(x,y,r,z1,z2):
    return cq.Solid.makeCylinder(r,z2-z1,V(x,y,z1))

def profile(vertices,y1,y2):
    return cq.Workplane('XZ',origin=(0,y2,0)).polyline(vertices).close().extrude(y2-y1).val()

def rounded(shape, axis, r):
    return cq.Workplane(obj=shape).edges('|'+axis).fillet(r).val()

def keyed(r, top, a, b):
    return rod(0,0,r,a,b).cut(block(-r-1,r+1,a-1,b+1,top,r+1))

def slot(x,z,r,dx,dz,a,b):
    web = (block(x,x+dx,a,b,z-r,z+r) if dx else block(x-r,x+r,a,b,z,z+dz))
    return web.fuse(rod(x,z,r,a,b),rod(x+dx,z+dz,r,a,b)).clean()

def turned(shape, angle):
    return shape.rotate((0,0,0),(0,1,0),angle)

def cam_lift(angle):
    return 3*(math.cos(math.radians(angle+60))-0.5)

@dataclass(frozen=True)
class Setup:
    length: float=23.4
    diameter: float=8.56
    neck: float=32
    running: float=0.50
    journal: float=0.25
    key_slack: float=0.20
    def __post_init__(self):
        if not (22.5 <= self.length <= 23.7 and 8.1 <= self.diameter <= 8.8):
            raise ValueError('Redesign the throat and depth outside this capsule envelope.')
        if not 29 <= self.neck <= 35:
            raise ValueError('Recheck the socket mounting pattern and throat for this neck.')

class Demonstrator:
    guide_z=(16,31)
    ties=[(x,z) for x in (-26,26) for z in (-17,17,37)]
    def __init__(self, cfg=Setup()):
        self.cfg=cfg
        self.parts={}
        self.seated=21.6-cfg.diameter/2
        self.throat=cfg.diameter/2+0.82
        self.build_body()
        self.build_rotor()
        self.build_drive()
        self.build_socket()
        self.build_station()
        self.fasteners()

    def add(self,name,solid,color,group,explode=(0,0,0),motion='fixed',bed=None):
        solid=solid.clean()
        if name in self.parts or not solid.isValid() or len(solid.Solids())!=1:
            raise ValueError(f'Check {name} (valid={solid.isValid()}, bodies={len(solid.Solids())})')
        self.parts[name]=(solid.Solids()[0],dict(name=name,color=color,group=group,
                                    motion=motion,explode=explode,bed=bed))

    def build_body(self):
        # Two extrusions leave both ports open and let the liners print on their faces.
        a=self.throat
        wall=profile([(a,0),(a,26),(21.5,52),(32,52),(33,51),(33,-56),
                      (22,-56),(22,-35),(18,-31),(7,-31),(7,-12),(a,-12)],-12.7,12.7)
        wall=wall.cut(rod(0,0,22+self.cfg.running,-14,14))
        wall=wall.cut(vertical(26,0,1.32,40,53))
        for y in (-7,7):
            wall=wall.cut(vertical(27.5,y,1.32,-57,-41))
        for x,z in self.ties:
            if x>0: wall=wall.cut(rod(x,z,1.8,-14,14))
        self.add('right_frame',wall,CREAM,'frame',(35,0,0),bed='front')
        self.add('left_frame',wall.mirror('YZ'),CREAM,'frame',(-35,0,0),bed='front')
        cheek=profile([(-33,-26),(-28,-31),(28,-31),(33,-26),(33,48),
                       (29,52),(-29,52),(-33,48)],12.7,16.7)
        for x,z in self.ties:
            cheek=cheek.cut(rod(x,z,1.8,11,18))
        front=cheek.mirror('XZ').cut(rod(0,0,5.5+self.cfg.journal,-18,-11))
        for z in (28,39):
            front=front.cut(rod(0,z,2.6,-18,-11))
        # Three recessed marks around the dial: inlet, carry, outlet.
        for deg in [0,90,180,270]:
            front=front.cut(turned(block(-.9,.9,-17.1,-15.95,19.5,23.2),deg))
        self.add('front_plate',front,NAVY,'cover',(0,-33,0),bed='rear')
        rear=cheek.cut(rod(0,0,7+self.cfg.journal,11,18))
        rear=rear.cut(rounded(block(-11.1,-6.5,11,18,35.9,47.1),'Y',.48))
        for z in self.guide_z:
            rear=rear.fuse(rod(-14,z,4.5,16.4,26.25))
            rear=rear.cut(rod(-14,z,1.32,13.1,27))
        self.add('rear_plate',rear,CREAM,'cover',(0,29,0),bed='front')

    def build_rotor(self):
        # The open-ended scoop and shaft socket are parallel to the print axis.
        s=self.cfg.key_slack
        hub=rod(0,0,22,-12.30,12.30).cut(keyed(5.5+s,4.2+s,-13,13))
        r=self.cfg.diameter/2+.37
        z=self.seated+.37
        notch=rod(0,z,r,-13,13).fuse(profile([(-r,z),(r,z),(r,20),(r+1.3,23),
                                              (-r-1.3,23),(-r,20)],-13,13))
        hub=hub.cut(notch)
        self.add('barrel',hub,TEAL,'drum',(0,-12,0),'rotate','front')
        knob=rod(0,0,17.8,-24,-17.1)
        for i in range(12):
            knob=knob.cut(turned(rod(0,20.1,3.6,-25,-16),i*30+15))
        knob=knob.cut(profile([(-3,8),(0,15),(3,8)],-25,-22.75))
        shaft=rod(0,0,5.5,-17.6,-12.55).fuse(keyed(5.5,4.2,-12.9,23.5))
        self.add('thumbwheel',knob.fuse(shaft),TEAL,'drive',(0,-89,0),'rotate','front')
        r=self.cfg.diameter/2
        h=self.cfg.length/2-r
        ball=lambda y: cq.Solid.makeSphere(r,V(0,y,self.seated),angleDegrees1=-90)
        cap=rod(0,self.seated,r,-h,h).fuse(ball(-h),ball(h))
        self.add('test_capsule',cap,RED,'pill',(0,0,62),'pill','dummy')

    def build_drive(self):
        s=self.cfg.key_slack
        # Integral crank pin in a captive horizontal slot. D-flat phased at the inlet.
        cam=rod(0,0,7,12.95,17.15).fuse(cq.Solid.makeCone(7,11.5,4.5,V(0,17.15,0),V(0,1,0)),
                                       rod(0,0,11.5,21.65,26))
        cam=cam.cut(keyed(5.5+s,4.2+s,12,23.85))
        cam=cam.cut(vertical(0,21.75,1.32,3.9,13))
        cam=cam.fuse(rod(3*math.sin(math.pi/3),1.5,2.6,25.6,32.1))
        self.add('crank',cam,AMBER,'drive',(0,52,0),'rotate','front')
        yoke=rounded(block(-19,9.5,26.6,31.6,-4.7,7.7),'Y',2.6)
        spine=rounded(block(-19,-9,26.6,31.6,-4.7,45.6),'Y',2.2)
        lug=rounded(block(-18,-6.6,26.6,31.6,39.7,45.6),'Y',1.5)
        yoke=yoke.fuse(spine,lug).clean()
        yoke=yoke.cut(slot(-3.35,1.5,2.9,6.7,0,25,33))
        for z in self.guide_z:
            yoke=yoke.cut(slot(-14,z-1.85,2.80,0,6.7,25,33))
        # Finger occupies only the left side of the widening funnel, above the throat.
        finger=profile([(-10.5,41),(-7.1,41),(-7.1,43.8),(-10.5,45)],-6.5,27.3)
        self.add('yoke',yoke.fuse(finger),AMBER,'agitator',(-14,93,0),'lift','rear')

    def build_socket(self):
        r=self.cfg.neck/2
        base=rounded(block(-32,32,-16.5,16.5,52,56),'Z',4)
        socket=base.fuse(vertical(0,0,r+3.6,52,71))
        socket=socket.cut(vertical(0,0,r+.4,56,72))
        throat=block(-r+2,r-2,-11.9,11.9,51,57).intersect(vertical(0,0,r-2,51,57))
        socket=socket.cut(throat)
        for x in (-26,26):
            socket=socket.cut(vertical(x,0,1.8,51,57))
        self.add('socket',socket,NAVY,'frame',(0,0,29),bed='bottom')
        bottle=(cq.Workplane('XZ').polyline([(r,56),(r,73),(22,79),(22,108),(20,110),
                   (0,110),(0,108),(19,108),(20,107),(20,80),(r-2,74),(r-2,56)])
                   .close().revolve(360,(0,0),(0,1)).val())
        self.add('bottle',bottle,'#A5CCDD','bottle',(0,0,79))

    def build_station(self):
        tray=rounded(block(-21,21,-31,26,-56,-39),'Z',5)
        tray=tray.cut(rounded(block(-18.5,18.5,-28.5,23.5,-52,-36),'Z',3))
        tray=tray.cut(rod(0,-37,8,-33,-27))
        self.add('catch_tray',tray,TEAL,'tray',(0,-75,-12),bed='bottom')
        base=rounded(block(-43,43,-44,44,-61,-56),'Z',9)
        for x in (-27.5,27.5):
            for y in (-7,7):
                base=base.cut(vertical(x,y,1.8,-63,-55),vertical(x,y,3.45,-62,-58.4))
        self.add('plinth',base,NAVY,'tray',(0,0,-36),bed='bottom')

    def fasteners(self):
        # Simplified shanks at pilot diameter wherever threads engage. No threads modeled.
        for i,(x,z) in enumerate(self.ties,1):
            screw=rod(x,z,1.5,-16.7,23.3).fuse(rod(x,z,2.9,-19.7,-16.7))
            nut=(cq.Workplane('XZ',origin=(x,19.1,z)).polygon(6,6.35)
                 .extrude(2.4).val().cut(rod(x,z,1.52,16,20)))
            self.add(f'tie_{i}',screw,METAL,'hardware',(0,-65,0))
            self.add(f'nut_{i}',nut,METAL,'hardware',(0,56,0))
        for i,z in enumerate(self.guide_z,1):
            a=rod(-14,z,2.5,26.25,32.25).cut(rod(-14,z,1.6,26,33))
            w=rod(-14,z,4.5,32.25,33.05).cut(rod(-14,z,1.6,32,34))
            b=rod(-14,z,1.3,17.05,33.05).fuse(rod(-14,z,2.85,33.05,36.05))
            for name,sh,offset in [('sleeve',a,65),('washer',w,116),('guide_screw',b,137)]:
                self.add(f'{name}_{i}',sh,METAL,'hardware',(0,offset,0))
        self.add('set_screw',vertical(0,21.75,1.30,4.2,10.2),DARK,'hardware',(0,52,12),'rotate')
        for i,x in enumerate((-26,26),1):
            a=vertical(x,0,1.3,44,56).fuse(vertical(x,0,2.9,56,59))
            self.add(f'socket_screw_{i}',a,METAL,'hardware',(0,0,49))
        for i,(x,y) in enumerate([(x,y) for x in (-27.5,27.5) for y in (-7,7)],1):
            a=vertical(x,y,1.3,-58.4,-44.4).fuse(vertical(x,y,3,-60.8,-58.4))
            self.add(f'foot_screw_{i}',a,METAL,'hardware',(0,0,-63))

    @staticmethod
    def mesh_out(obj,path):
        obj.exportStl(str(path),tolerance=.018,angularTolerance=.095,relative=False)
        mesh=tm.load_mesh(path)
        # Sphere pole triangles can collapse during conversion to single precision.
        good=mesh.nondegenerate_faces()
        if not good.all():
            mesh.update_faces(good)
            mesh.remove_unreferenced_vertices()
            mesh.export(str(path))
        if path.parent.name=='print':
            mesh.apply_translation((0,0,-mesh.bounds[0,2]))
            mesh.export(str(path))
        if not mesh.is_volume or mesh.body_count!=1:
            raise ValueError(f'Invalid mesh {path}')
        return mesh

    def export(self,dest,tag):
        for d in ('checks','checks/mesh','models','print'):
            (dest/d).mkdir(parents=True,exist_ok=True)
        rows=[]
        assembly=cq.Assembly(name='Drum')
        scene=tm.Scene(base_frame='world')
        for name,(obj,p) in self.parts.items():
            path=dest/'checks/mesh'/f'{name}_{tag}.stl'
            m=self.mesh_out(obj,path)
            rows.append(dict(p,mesh=str(path.relative_to(dest))))
            col=bytes.fromhex(p['color'][1:])
            alpha=0.37 if name=='bottle' else 1
            assembly.add(obj,name=name,color=cq.Color(*[n/255 for n in col],alpha))
            m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(
                baseColorFactor=[*col,round(255*alpha)],metallicFactor=.45 if p['group']=='hardware' else .03,
                roughnessFactor=.56,alphaMode='BLEND' if alpha<1 else 'OPAQUE'))
            scene.add_geometry(m,geom_name=name,node_name=name)
            bed=p['bed']
            if bed:
                print_obj=obj
                if bed in ['rear','front']:
                    print_obj=obj.rotate((0,0,0),(1,0,0),90 if bed=='front' else -90)
                if bed=='dummy':
                    print_obj=obj.rotate((0,0,0),(0,0,1),90)
                bb=print_obj.BoundingBox()
                print_obj=print_obj.translate((-(bb.xmin+bb.xmax)/2,-(bb.ymin+bb.ymax)/2,-bb.zmin))
                self.mesh_out(print_obj,dest/'print'/f'{name}_{tag}.stl')
        (dest/f'checks/scene_{tag}.json').write_text(json.dumps(dict(parts=rows),indent=2))
        # GLB uses metres and Y up. The CAD source and printable meshes use millimetres and Z up.
        scene.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]) @ np.diag([.001,.001,.001,1]))
        scene.export(file_obj=str(dest/f'models/assembly_{tag}.glb'))
        assembly.export(str(dest/f'models/assembly_{tag}.step'))
        print('Exported',len(rows),'parts',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--tag',default=datetime.now().strftime('%y%m%d_%H%M'))
    ap.add_argument('--out',type=Path,default=Path.cwd())
    ap.add_argument('--neck',type=float,default=32)
    args=ap.parse_args()
    if (args.out/f'checks/scene_{args.tag}.json').exists(): raise FileExistsError('Choose a fresh output folder or tag.')
    Demonstrator(Setup(neck=args.neck)).export(args.out,args.tag)
