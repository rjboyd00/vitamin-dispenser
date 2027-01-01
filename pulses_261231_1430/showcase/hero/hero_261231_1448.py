"""Open section of the 8-pitch mechanism. Camera and light rig for a title shot."""
from pathlib import Path
import time, math, sys, os, subprocess
from datetime import datetime
from pitch_capture_261231_1443 import SHIFT,shape,np,dest,p
import bpy, bmesh, mathutils
from scipy.spatial import ConvexHull
from mathutils import Vector
from PIL import Image
from math import pi,cos,sin,radians
HERE=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.threads_mode='FIXED';sc.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='METAL'
prefs.refresh_devices()
for d in prefs.devices:d.use=(d.type=='METAL')
sc.cycles.device='GPU'
sc.render.use_border=True
sc.render.border_min_x=.46875
sc.render.border_max_x=.9375
sc.render.use_crop_to_border=True
sc.cycles.denoising_use_gpu=True
sc.cycles.samples=32
sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1
sc.cycles.glossy_bounces=2
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=False
sc.render.use_persistent_data=True
sc.render.resolution_percentage=100
W,H=1280,720
sc.render.resolution_x=W;sc.render.resolution_y=H
sc.render.film_transparent=True
sc.render.image_settings.file_format="PNG"
sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new("World");sc.world.use_nodes=True
world=sc.world.node_tree.nodes['Background']
world.inputs['Color'].default_value=(.19,.34,.55,1)
world.inputs['Strength'].default_value=.57
TR=np.load(dest)['walk']
def mat(name,c,metal=.25,rough=.31):
    m=bpy.data.materials.new(name);m.use_nodes=True
    ps=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough)]:ps.inputs[k].default_value=v
    return m
body=mat('case',(.013,.083,.135),.49,.31)
liner=mat('lining',(.038,.21,.29),.32,.35)
steel=mat('cobalt',(.019,.22,.50),.48,.26)
sky=mat('azure',(.04,.50,.94),.54,.28)
turq=mat('turquoise',(.007,.64,.56),.39,.24)
dark=mat('midnight',(.01,.04,.084),.49,.38)
silver=mat('satin',(.31,.55,.68),.65,.31)
highlight=mat('edge',(.27,.72,.80),.52,.25)
shell=mat('bottle',(.07,.29,.38),.38,.29)
yellow=mat('shell yellow',(.99,.54,.008),.045,.24)
orange=mat('shell orange',(.96,.22,.004),.06,.26)
edge=mat('shell seam',(.72,.20,.004),.09,.21)
def build(name,verts,faces,m,bev=0.,smooth=False):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob)
    mesh.materials.append(m)
    bm=bmesh.new();bm.from_mesh(mesh)
    if bev:
        bmesh.ops.dissolve_limit(bm,angle_limit=.0001,verts=bm.verts[:],edges=bm.edges[:],use_dissolve_boundaries=False)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(mesh);bm.free()
    for f in mesh.polygons:f.use_smooth=smooth
    if bev>0:
        be=ob.modifiers.new('soften','BEVEL');be.width=bev;be.segments=4;be.angle_limit=.38;be.limit_method='ANGLE'
        be.harden_normals=True
        norm=ob.modifiers.new('normals','WEIGHTED_NORMAL');norm.keep_sharp=True
    return ob
def convex(name,arr,m,bev=0):
    v=np.array(arr,dtype=float);sh=ConvexHull(v)
    return build(name,v.tolist(),sh.simplices.tolist(),m,bev)
def lathe(name,profile,m,ang=2*pi,start=0,n=96,bevel=0):
    vs=[];fs=[];closed=(ang==2*pi);rows=len(profile)
    end=n if closed else n+1
    for j in range(end):
        t=start+ang*j/n
        for r,z in profile:vs.append((r*cos(t),r*sin(t),z))
    for j in range(n):
        for i in range(rows):
            a=j*rows+i;b=((j+1)%end)*rows+i
            c=j*rows+(i+1)%rows;d=((j+1)%end)*rows+(i+1)%rows
            fs.append((a,b,d,c))
    if not closed:
        fs.extend([list(range(rows)),list(range(n*rows,(n+1)*rows))])
    return build(name,vs,fs,m,bevel,True)
def pills():
    R=p['diameter']/2;L=p['length']*.5-R
    arc=np.linspace(0,pi*.5,13)
    profile=[(R*cos(t),-L-R*sin(t)) for t in arc[::-1]]
    profile[0]=(.001,profile[0][1])
    profile.extend([(R,-.10),(R-.05,-.055),(R-.05,.02),(R,.08),(R,L)])
    profile.extend([(max(.001,R*cos(t)),L+R*sin(t)) for t in arc[1:]])
    ob=lathe('capsules',profile,yellow,n=48)
    ob.data.materials.append(orange);ob.data.materials.append(edge)
    for f in ob.data.polygons:
        z=f.center.z;f.material_index=1 if z<-.06 else 2 if z<.07 else 0
    out=[ob]
    for i in range(15):
        u=ob.copy();sc.collection.objects.link(u);out.append(u)
    return out
caps=pills()
# Replace the 16 convex wall strips with a smooth cutaway at the model radii.
def bottle(name,profile,m,bev=.3):
    ob=lathe(name,profile,m,pi,radians(101),96,bev)
    ob.location=(0,-58,0)
    return ob
bottle('bottle',[(17,91),(17,109.5),(17.18,110.23),(21.5,115.35),(22,116.5),(22,142),(21.75,143.3),(21,144.35),(20,144.5),(20,116.4),(15,110),(15,91)],shell)
bottle('collar',[(17.04,92),(17.04,100),(18.6,100),(18.6,92)],steel)
for z in [92.6,94.4,96.2,98.]:
    bottle('collar-ridges',[(18.55,z),(19.03,z),(19.03,z+.62),(18.55,z+.62)],highlight,.12)
bottle('neck-rim',[(17,102.4),(18,102.4),(18,104.1),(17,104.1)],silver)
bottle('end-rim',[(20,143.7),(21.4,143.7),(21.4,145.3),(20,145.3)],highlight)
lid=lathe('bottom',[(.001,144),(21,144),(21,145.8),(20,146.3),(.001,146.3)],shell,bevel=.3)
lid.location=(0,-58,0)
motions=[]; drum=[]
for o in shape(SHIFT,'H24'):
    k=o['id'];typ=o['role'];v=np.array(o['vertices'])
    if k<48 or k in (50,52,56,64,94,120,129) or 95<=k<=119 or typ=='outrigger' and k==61:continue
    if typ=='cover':v[:,0]=np.minimum(v[:,0],-3.5)
    if k in (48,49,53,54,55,57,58):v[:,0]=np.minimum(v[:,0],1)
    m=body;be=.45
    if k in (68,53,55,54):m=liner
    if k in (48,49,51):m=silver;be=.35
    if k in (65,66,67):m=body;be=.18
    if k in (130,131):m=turq if k==130 else sky;be=.38
    if k in (60,61):m=turq if k==60 else sky;be=.16
    if k in (58,62,63,69,70,71):m=silver;be=.13
    if 72<=k<=92:m=dark;be=0
    if o.get('rotor'):m=steel if k in (121,125) else sky;be=.17
    ob=convex(typ,v,m,be)
    if o['move']:motions.append((ob,o['move']-1))
    if o.get('rotor'):drum.append(ob)
# Front disc removed to expose slot profile. A narrow section of its rim is left.
ring=lathe('rim',[(20.65,12.39),(22,12.39),(22,14.8),(20.65,14.8)],highlight,bevel=.17)
ring.rotation_euler.x=-pi/2
def area(name,pos,power,size,col,target=(0,-31,52)):
    light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='DISK';light.size=size;light.color=col
    o=bpy.data.objects.new(name,light);sc.collection.objects.link(o)
    o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('key',(125,-143,196),440000,116,(1,.92,.78))
area('fill',(65,84,92),270000,92,(.52,.8,1))
area('rim',(-75,-40,162),780000,78,(.41,.83,1))
area('kick',(115,60,-30),120000,100,(.33,.69,1))
ca=bpy.data.cameras.new('lens');ca.type='ORTHO';cam=bpy.data.objects.new('Camera',ca);sc.collection.objects.link(cam);sc.camera=cam
def pose(i,n=160):
    q=i/(n-1);a=0.5-0.5*cos(pi*q)
    ang=radians(21+30*a);el=radians(10+5*a)
    ca.ortho_scale=367-96*a
    central=Vector((0,-28,57-29*a))
    cam.location=central+Vector((cos(el)*cos(ang),cos(el)*sin(ang),sin(el)))*480
    cam.rotation_euler=(central-cam.location).to_track_quat('-Z','Y').to_euler()
    ca.shift_x=-.195
    row=TR[i if i<=50 else 50+(i-50)*2]
    for o in drum:o.rotation_euler.y=row[1]
    for o,j in motions:o.location=(0,*row[-8:].reshape(4,2)[j])
    for o,s in zip(caps,row[2:-8].reshape(-1,6)):
        o.location=s[:3];o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector(s[3:]).to_track_quat('Z','Y')
def frame(i,output):
    pose(i);sc.render.filepath=str(output)
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    frames=HERE/'frames_261231_1448';frames.mkdir(exist_ok=True)
    for i in [0,159,74,120,*range(160)]:
        png=frames/f'hero{i:03d}_261231_1448.png'
        if png.exists():continue
        t=time.time();frame(i,png)
        print('Frame',i,time.time()-t,flush=True)
