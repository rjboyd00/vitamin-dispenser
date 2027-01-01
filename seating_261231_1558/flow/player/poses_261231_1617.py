"""Export MuJoCo's own convex geometry and sampled world poses for the local player.

Geometry positions are in each body's local frame. Position and quaternion samples
are absolute, in mm and (w,x,y,z) order. Analytic cylinders and brush tips are
tessellated for display. This module does not advance dynamics or rerun contacts.
"""
from __future__ import annotations
from itertools import product
from math import pi
import sys
import numpy as np
import mujoco as mj

JOINT_PART = {'ly':'left', 'ry':'right', 'hl':'wingL', 'hr':'wingR',
              'rot':'wing', 'brush':'brush', 'drum':'rotor', 'gl':'support', 'gr':'support'}
G = mj.mjtGeom

def box(half):
    vertices=np.array(list(product([-1,1],repeat=3)))*half
    triangles=[]
    for k in range(3):
        for sign in (-1,1):
            ids=np.flatnonzero(vertices[:,k]*sign>0)
            u,v,w,x=ids
            triangles.extend([[u,v,w],[w,v,x]])
    return vertices,np.array(triangles)

def round_primitive(size,rounded):
    radius,length=size[:2]
    sides=24 if rounded else 64
    a=np.linspace(0,2*pi,sides,endpoint=False)
    rim=np.c_[np.cos(a),np.sin(a)]
    phi=np.linspace(0,pi/2,9)[:-1] if rounded else [0.]
    rings=[(radius*np.cos(t),length+radius*np.sin(t)) for t in phi]
    rings=[(r,-z) for r,z in reversed(rings)]+rings
    vertices=np.vstack([np.c_[r*rim,np.full(sides,z)] for r,z in rings])
    top=len(vertices)
    h=length+(radius if rounded else 0.)
    vertices=np.vstack([vertices,[0,0,h],[0,0,-h]])
    tris=[]
    for j in range(sides):
        x=(j+1)%sides
        tris.extend([[top+1,j,x],[top,top-sides+j,top-sides+x]])
        for k in range(len(rings)-1):
            u=k*sides+j;v=k*sides+x
            tris.extend([[u,v,v+sides],[u,v+sides,u+sides]])
    return vertices,np.array(tris)

def local_geometry(m,i):
    kind=G(int(m.geom_type[i]))
    if kind==G.mjGEOM_MESH:
        k=m.geom_dataid[i]
        a=m.mesh_vertadr[k];b=m.mesh_faceadr[k]
        v=m.mesh_vert[a:a+m.mesh_vertnum[k]].astype(float)
        f=m.mesh_face[b:b+m.mesh_facenum[k]].copy()
    elif kind==G.mjGEOM_BOX:
        v,f=box(m.geom_size[i])
    elif kind in (G.mjGEOM_CYLINDER,G.mjGEOM_CAPSULE):
        v,f=round_primitive(m.geom_size[i],kind==G.mjGEOM_CAPSULE)
    else:
        raise ValueError(f'Unhandled display geometry {mj.mjtGeom(kind)} at {i}')
    # Mesh principal axes are relative to the geom, which itself can be rotated
    # in its body. Include that fixed transform once, outside the sampled poses.
    rot=np.empty(9)
    mj.mju_quat2Mat(rot,m.geom_quat[i])
    v=v@rot.reshape(3,3).T+m.geom_pos[i]
    if f.min()<0 or f.max()>=len(v):raise ValueError(f'Invalid face in geom {i}')
    a,b,c=v[f].transpose((1,0,2))
    normals=np.cross(b-a,c-a)
    wrong=np.sum(normals*(a-v.mean(axis=0)),axis=1)<0
    f[wrong]=f[wrong][:,[0,2,1]]
    return v,f

def fixed_parts(scene):
    # The scene appends world parts in XML order, ahead of articulated bodies.
    # Preserve the source labels for the display switches.
    design=scene.design
    roles=['bottle']*17 if design.module in ('line','hopper') else []
    if design.module!='hopper':
        fixture=sys.modules[type(scene).__module__]
        hw=fixture.HARDWARE
        key=design.end+('_fork' if design.gate!='bare' else '')
        source=fixture.parts(scene.cases[0],hw['stock']) if design.end=='matched' else hw[key]
        for item in source:
            if item['move'] or item['rotor']:continue
            if design.module=='stairs' and item['id'] not in (54,59,60,61,62,63,64,68,94):continue
            roles.append(item['role'])
    # Open-detector fixtures omit the catch floor.
    if len(roles)!=int(scene.model.body_geomnum[0]) and 'catch_floor' in roles:
        roles.remove('catch_floor')
    if len(roles)!=int(scene.model.body_geomnum[0]):
        raise ValueError('Fixed geometry count changed. Check the viewer role map.')
    return roles

def style(label):
    if label=='bottle':return 'bottle'
    if label in ('exit','lip_bridge'):return 'ramp'
    if label.startswith('exit_bank'):return 'guide'
    if label in ('safety_bed','catch_floor'):return 'floor'
    if label.startswith('bore'):return 'bore'
    return 'housing'

def movie(scene,rec):
    """Return pure JSON data for one scene.motion(..., stride=10 ms) recording."""
    m=scene.model
    r=np.asarray(rec,dtype=np.float64)
    if r.ndim!=2 or r.shape[1]!=m.nq or not len(r) or not np.isfinite(r).all():
        raise ValueError('Expected finite MuJoCo qpos samples for this scene')
    fixed=fixed_parts(scene)
    d=mj.MjData(m)
    # Fresh MjData avoids changing the solver's state or sharing a render context.
    frames=np.empty((len(r),m.nbody,7))
    for k,q in enumerate(r):
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        frames[k,:,:3]=d.xpos
        frames[k,:,3:]=d.xquat
    if not np.allclose(np.linalg.norm(frames[:,:,3:],axis=2),1,atol=2e-5):
        raise ValueError('Invalid quaternion in world pose samples')
    parts=[]
    items=[]
    for i in range(m.ngeom):
        b=int(m.geom_bodyid[i])
        body=m.body(b)
        name=body.name
        joint=m.joint(int(m.body_jntadr[b])).name if m.body_jntnum[b] else ''
        if b==0:
            label=fixed[i]
            role=style(label)
        elif name.startswith('p') and name[1:].isdigit():
            j=int(name[1:]);case=scene.cases[j]
            label=name;role='pill'
            items.append(dict(body=b,index=j,case_id=int(case.get('case_id',case['id'])),
                              label=str(case.get('label',name)),shape=str(case['shape']),
                              mm=[float(case[k]) for k in ('length_mm','width_mm','thickness_mm')],
                              g=float(case['mass_g']),proxy=bool(case.get('mass_proxy',False))))
        else:
            label=joint or 'deck'
            role=JOINT_PART.get(joint,'wing')
            if role=='rotor' and G(int(m.geom_type[i]))==G.mjGEOM_CYLINDER:role='disc'
        v,f=local_geometry(m,i)
        # One-sided pocket walls can hide an otherwise visible seated item.
        if role=='rotor' and (v[:,0].min()>0 or v[:,0].max()<0):
            role='cheek'
        parts.append(dict(geom=i,body=b,tag=label,role=role,
                          v=v.round(6).ravel().tolist(),f=f.ravel().tolist()))
    if len(items)!=len(scene.cases):raise ValueError('Pill body count mismatch')
    spec=scene.design
    timing=spec.drive()
    mechanism=dict(hopper=spec.hopper,stair=spec.stair,end=spec.end,gate=spec.gate,
                   hz=float(timing[1]),trigger_s=float(timing[-2]))
    return dict(module=spec.module,design=spec.name,dt=.01,mechanism=mechanism,
                parts=parts,items=items,frames=frames.round(8).tolist())
