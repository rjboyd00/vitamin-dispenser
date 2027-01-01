"""Neutral-position contact solids in the simulator's frame. No fabricated hardware."""
import csv,sys
from pathlib import Path
from datetime import datetime
import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/'source'))
import feed_261230_1530 as engine
from qualify_261231_0021 import REG

# RGB colors (sRGB) are purely for selection in a viewer.
GROUPS={
 'Rail_left':('capped_v', (60,), '#316CAF'),
 'Rail_right':('capped_v',(61,), '#E87748'),
 'Ledge_left':('outrigger',(60,), '#85ABBA'),
 'Ledge_right':('outrigger',(61,), '#85ABBA'),
 'Transfer_floor':('exit',(62,), '#F8BE54'),
 'Transfer_left':('exit_bank_left',(63,), '#E9A333'),
 'Transfer_right':('exit_bank_right',(64,), '#E9A333'),
 'Throat_left':(None,(69,), '#218579'),
 'Throat_right':(None,(95,), '#218579'),
 'Flare_left':(None,(70,), '#5FBBA6'),
 'Flare_right':(None,(96,), '#5FBBA6'),
 'Cover':('cover',(65,66,67),'#A3B4C8')
}
def polyhedron(points):
    v=np.asarray(points)
    hull=ConvexHull(v)
    faces=[]
    if len(v)==6:
        # The archived banks have submicron departures from coplanarity.
        # Keep their exact hull triangles instead of projecting onto a common plane.
        for eq,tri in zip(hull.equations,hull.simplices):
            a,b,c=v[tri]
            if np.cross(b-a,c-a)@eq[:3]<0:b,c=c,b
            wire=cq.Wire.makePolygon([cq.Vector(*p) for p in (a,b,c)],close=True)
            faces.append(cq.Face.makeFromWires(wire))
    for eq in ([] if faces else np.unique(hull.equations.round(10),axis=0)):
        n=eq[:3]
        vs=v[abs(v@n+eq[3])<1e-7]
        x=np.eye(3)[np.argmin(abs(n))]
        a=np.cross(x,n)
        b=np.cross(n,a)
        idx=ConvexHull(np.column_stack((vs@a,vs@b))).vertices
        loop=cq.Wire.makePolygon([cq.Vector(*p) for p in vs[idx]],close=True)
        faces.append(cq.Face.makeFromWires(loop))
    body=cq.Solid.makeSolid(cq.Shell.makeShell(faces))
    assert body.isValid() and abs(hull.volume-body.Volume())<1e-5
    return body
def xyz(s):
    return np.array([v.toTuple() for v in s.Vertices()])
def tolerance(a,b):
    assert np.allclose(a,b,rtol=0,atol=2e-6),(a,b)
def compare(a,b):
    tolerance(a.Volume(),b.Volume())
    for i,j in ((a,b),(b,a)):
        d=np.linalg.norm(xyz(i)[:,None,:]-xyz(j)[None,:,:],axis=-1)
        assert d.min(axis=1).max()<2e-6,d.min(axis=1)
    assert b.isValid()
def cad_color(code):
    return cq.Color(*(int(code[i:i+2],16)/255 for i in (1,3,5)),1.,True)
def fixed_overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())
def metrics(bodies,size,variant):
    entry=REG[variant]
    lip=-12.675 if size=='H24' else -11.775
    left,right=(bodies[f'Rail_{s}'] for s in ['left','right'])
    groove=left.distance(right)
    throat=bodies['Throat_left'].distance(bodies['Throat_right'])
    steps=xyz(right)
    slot=2*steps[:,0].min()
    mouth=2*np.unique(steps[:,0].round(7))[1]
    edge=steps[abs(steps[:,1]-steps[:,1].max())<1e-5]
    inner=edge[abs(edge[:,0]-1.4)<1e-5,2].max()
    floor=xyz(bodies['Transfer_floor'])
    roof=xyz(bodies['Cover'])
    def top(y):return floor[abs(floor[:,1]-y)<1e-5,2].max()
    def lower(y):return roof[abs(roof[:,1]-y)<1e-5,2].min()
    front=lip-9
    drop=top(front)-top(lip)
    gap=front-steps[:,1].max()
    upper=lower(front)
    clearance=upper-top(front)
    tolerance([drop,groove,slot,gap,top(lip),inner],[entry.drop,2.8,2.8,3.05,24,25.98+entry.boost-1.35])
    tolerance([mouth,throat],[10.06,9.75] if size=='H24' else [9.10,8.85])
    tolerance(upper,25.98+9+(14.2272 if size=='H24' else 13.1661)-entry.hood)
    overlap=sum(fixed_overlap(bodies[k],bodies['Cover']) for k in ('Transfer_left','Transfer_right'))
    assert (overlap>0)==bool(entry.hood)
    return dict(bottom_slot_mm=slot,mouth_mm=mouth,throat_mm=throat,neutral_rail_to_toe_y_mm=gap,
      last_rail_inside_edge_z_mm=inner,transfer_start_z_mm=top(front),transfer_end_z_mm=top(lip),
      transfer_drop_mm=drop,transfer_start_roof_z_mm=upper,transfer_start_vertical_opening_mm=clearance,
      static_cover_bank_intersection_mm3=overlap)
def build(name,size,stamp):
    path=HERE/f'{name}_{size.lower()}_{stamp}.step'

    asm=cq.Assembly(name=f'{name}_{size}')
    parts=engine.shape(name,size)
    bodies={}
    for key,(role,ids,color) in GROUPS.items():
        raw=[p for p in parts if p['id'] in ids and (role is None or p['role']==role)]
        assert len(raw)==(5 if role=='capped_v' else len(ids))
        pieces=[polyhedron(p['vertices']) for p in raw]
        # Eliminate partition faces within a single named component only.
        part=pieces[0] if len(pieces)==1 else pieces[0].fuse(*pieces[1:]).clean()
        assert part.isValid() and len(part.Solids())==1,(key,part.isValid(),len(part.Solids()))
        tolerance(part.Volume(),sum(s.Volume() for s in pieces))
        bodies[key]=part.Solids()[0]
        asm.add(bodies[key],name=key,color=cad_color(color))
    if not path.exists():asm.export(str(path))
    read=cq.Assembly.importStep(str(path))
    assert len(read.toCompound().Solids())==len(GROUPS)
    recovered={k:read.objects[k].obj for k in GROUPS}
    for k,part in recovered.items():
        compare(bodies[k],part)
        assert read.objects[k].color is not None,k
    dims=metrics(recovered,size,name)
    print(path.name,dims,flush=True)
    return dict(file=path.name,solid_count=len(recovered),**{k:round(float(v),7) for k,v in dims.items()})
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    rows=[build(design,insert,tag) for insert in ('H24','H22') for design in ('twelve_neat','old_stock')]
    with (HERE/f'geometry_checks_{tag}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
