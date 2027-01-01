"""Render the drum assembly directly from its static scene record, in a background Python process.

Run with Python 3.11, bpy 4.3, numpy, and trimesh installed. The scene and
meshes should be in the project folder. Use --draft to check composition.
"""
import argparse
import json
import math
from datetime import datetime
from pathlib import Path

import bpy
import numpy as np
import trimesh
from mathutils import Matrix, Vector

PROJECT = Path(__file__).resolve().parents[1]
MM = .01
CROP = .035  # avoid slicing exactly on meshed vertices at y = 0


def linear(value):
    s = int(value, 16) / 255.
    return s / 12.92 if s < .04045 else ((s + .055) / 1.055) ** 2.4


def color(code):
    code = code.lstrip("#")
    return tuple(linear(code[i:i + 2]) for i in (0, 2, 4)) + (1.,)


def polymer(code, name, metal=False, cut=False):
    """Hatch sawn surfaces gently to distinguish them from full exterior faces."""
    key = f'{code} {name} {cut} {metal}'
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    graph = mat.node_tree
    bsdf = graph.nodes.get('Principled BSDF')
    base = color(code)
    bsdf.inputs['Base Color'].default_value = base
    bsdf.inputs['Metallic'].default_value = .63 if metal else 0
    bsdf.inputs['Roughness'].default_value = .33 if metal else .52
    if name == 'Seamless paper':
        ao = graph.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 3
        ao.inputs['Distance'].default_value = .34
        ao.inputs['Color'].default_value = base
        graph.links.new(ao.outputs[0], bsdf.inputs['Base Color'])
    if name == 'pill':
        bsdf.inputs['Roughness'].default_value = .27
        bsdf.inputs['Coat Weight'].default_value = .22
    if cut:
        coord = graph.nodes.new('ShaderNodeTexCoord')
        axis = graph.nodes.new('ShaderNodeVectorMath')
        axis.operation = 'DOT_PRODUCT'
        axis.inputs[1].default_value = (1 / (3.5 * MM), 0, 1 / (3.5 * MM))
        graph.links.new(coord.outputs['Object'], axis.inputs[0])
        band = graph.nodes.new('ShaderNodeMath')
        band.operation = 'FRACT'
        graph.links.new(axis.outputs['Value'], band.inputs[0])
        ramp = graph.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = .11
        ramp.color_ramp.elements[0].color = tuple(.64 * c + .015 for c in base[:3]) + (1.,)
        ramp.color_ramp.elements[1].position = .14
        ramp.color_ramp.elements[1].color = tuple(.96 * c + .032 for c in base[:3]) + (1.,)
        graph.links.new(band.outputs[0], ramp.inputs[0])
        graph.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    return mat


def geometry(name, verts, tris):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], tris)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def rotate_y(angle):
    return Matrix.Rotation(math.radians(angle), 4, 'Y')


def pose(part, angle):
    if part['motion'] in {'rotate', 'pill'}:
        return rotate_y(angle)
    if part['motion'] == 'lift':
        return Matrix.Translation((0, 0, MM * 3 * (math.cos(math.radians(angle + 60)) - .5)))
    return Matrix.Identity(4)


class Product:
    def __init__(self, parts, section, yaw, angle, scale):
        self.section = section
        self.models = []
        self.projected = []
        self.angle = angle
        self.scale = scale
        turn = Matrix.Rotation(math.radians(yaw), 4, 'Z')
        self.slice = None
        if section:
            bpy.ops.mesh.primitive_cube_add(size=4, location=(0, -2 + CROP * MM, 0))
            self.slice = bpy.context.object
        for part, tri in parts:
            shape = self.mount(part, tri)
            if shape:
                shape.matrix_world = turn @ Matrix.Scale(scale, 4) @ shape.matrix_world
                self.models.append(shape)
                points = np.array([v.co[:] for v in shape.data.vertices])
                transform = np.array(shape.matrix_world)
                self.projected.append(points @ transform[:3,:3].T + transform[:3,3])
        if self.slice is not None:
            bpy.data.objects.remove(self.slice, do_unlink=True)
        self.projected = np.concatenate(self.projected)
        self.move(0,0,-self.projected[:,2].min())

    def mount(self, part, tri):
        group = part['group']
        name = part['name']
        metal = group == 'hardware'
        col = part['color']
        transform = np.array(pose(part, self.angle))
        points = np.asarray(tri.vertices) * MM @ transform[:3,:3].T + transform[:3,3]
        split = self.section and group not in ('pill','tray','agitator')
        if split and points[:,1].max() <= CROP * MM:
            return None
        obj = geometry(name, points.tolist(), np.asarray(tri.faces).tolist())
        obj.data.materials.append(polymer(col, group, metal))
        if split and points[:,1].min() < CROP * MM:
            obj.data.materials.append(polymer(col, group, metal, True))
            cut = obj.modifiers.new('Cross section', 'BOOLEAN')
            cut.solver = 'EXACT'
            cut.operation = 'DIFFERENCE'
            cut.object = self.slice
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=cut.name)
            if not obj.data.polygons:
                raise RuntimeError(f'Missing section after cutting {name}')
            for face in obj.data.polygons:
                face.material_index = int(face.normal.y < -.99999 and abs(face.center.y - MM * CROP) < .00005)
        for face in obj.data.polygons:
            face.use_smooth = True
        obj.data.set_sharp_from_angle(angle=math.radians(37))
        bevel = obj.modifiers.new('Edge highlights', 'BEVEL')
        bevel.width = .12 * MM
        bevel.limit_method = 'ANGLE'
        bevel.angle_limit = math.radians(40)
        bevel.segments = 3
        bevel.harden_normals = True
        normal = obj.modifiers.new('Planar highlights', 'WEIGHTED_NORMAL')
        normal.keep_sharp = True
        return obj

    def move(self, x, y, z):
        delta = Vector((x,y,z))
        self.projected += np.array(delta)
        for model in self.models:
            model.location += delta


class Studio:
    def __init__(self, width, samples, elevation):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = s = bpy.context.scene
        s.render.engine = 'CYCLES'
        s.cycles.device = 'CPU'
        s.render.threads_mode='FIXED'
        s.render.threads=7
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = .032
        s.cycles.max_bounces = 5
        s.cycles.diffuse_bounces = 3
        s.cycles.glossy_bounces = 3
        s.cycles.sample_clamp_indirect = 3
        s.render.resolution_x = width
        s.render.resolution_percentage = 100
        s.render.image_settings.file_format = 'PNG'
        s.render.image_settings.color_mode = 'RGB'
        s.render.image_settings.compression = 22
        s.view_settings.view_transform = 'Khronos PBR Neutral'
        s.world = bpy.data.worlds.new('Soft daylight')
        s.world.use_nodes = True
        s.world.node_tree.nodes.get('Background').inputs[0].default_value = (.63,.67,.72,1)
        s.world.node_tree.nodes.get('Background').inputs[1].default_value = .44
        self.elev = math.radians(elevation)
        bpy.ops.mesh.primitive_plane_add(size=100)
        floor = bpy.context.object
        floor.data.materials.append(polymer('B6B4B1','Seamless paper'))
        self.panel('Key light',(-3.2,-3.8,5),490,2.8,(1,.96,.90))
        self.panel('Fill light',(3.1,-2.3,2.8),108,3,(.84,.92,1.))
        self.panel('Rim light',(1.5,3,4.4),395,3,(1,.99,.96))

    def panel(self, name, p, energy, width, tint):
        bpy.ops.object.light_add(type='AREA',location=p)
        obj = bpy.context.object
        obj.name = name
        obj.data.shape = 'DISK'
        obj.data.size = width
        obj.data.energy = energy
        obj.data.color = tint
        obj.rotation_euler = (Vector((0,0,.55))-obj.location).to_track_quat('-Z','Y').to_euler()

    def frame(self, left, right):
        left.move(-.14-left.projected[:,0].max(),0,0)
        right.move(.14-right.projected[:,0].min(),.24,0)
        cloud = np.concatenate([left.projected,right.projected])
        vertical = np.array((0, math.sin(self.elev), math.cos(self.elev)))
        height = cloud @ vertical
        width = cloud[:,0]
        center = Vector(((width.min()+width.max())*.5,0,0)) + Vector(vertical) * ((height.min()+height.max())*.5 - .012)
        look = Vector((0, math.cos(self.elev), -math.sin(self.elev)))
        bpy.ops.object.camera_add(location=center - look * 7)
        camera = bpy.context.object
        camera.rotation_euler = look.to_track_quat('-Z','Y').to_euler()
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = np.ptp(width) + .29
        self.scene.camera = camera
        self.scene.render.resolution_y = round(self.scene.render.resolution_x * (np.ptp(height) + .22) / camera.data.ortho_scale)

    def render(self, path):
        if path.exists():
            raise FileExistsError(path)
        self.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--scene',type=Path,default=PROJECT/'checks'/'scene_261229_1555.json')
    p.add_argument('--width',type=int)
    p.add_argument('--samples',type=int)
    p.add_argument('--elevation',type=float,default=16)
    p.add_argument('--left',type=float,default=-19)
    p.add_argument('--right',type=float,default=150)
    p.add_argument('--angle',type=float,default=54)
    p.add_argument('--output',type=Path)
    p.add_argument('--with-bottle',action='store_true')
    args=p.parse_args()
    if not 0 <= args.angle <= 90:
        p.error('Only the first quarter turn is supported by the still render.')
    specs=json.loads(args.scene.read_text())['parts']
    parts=[(d,trimesh.load_mesh(PROJECT/d['mesh'])) for d in specs
           if args.with_bottle or d['name'] != 'bottle']
    studio=Studio(args.width or (880 if args.draft else 2100), args.samples or (6 if args.draft else 40), args.elevation)
    left=Product(parts,True,args.left,args.angle,1)
    right=Product(parts,False,args.right,args.angle,.9)
    studio.frame(left,right)
    prefix='checks/render_draft' if args.draft else 'drum_preview'
    studio.render(args.output or PROJECT/f'{prefix}_{datetime.now():%y%m%d_%H%M}.png')


if __name__=='__main__':
    main()
