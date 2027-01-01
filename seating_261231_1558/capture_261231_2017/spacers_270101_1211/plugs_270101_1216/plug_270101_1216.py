"""Static fit studies for removable L inserts in an unmodified stock fork drum."""
from pathlib import Path
import numpy as np
import json,io,sys,subprocess
from scipy.spatial import ConvexHull
import cadquery as cq
import trimesh
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from throat_block_270101_1213 import ROOT,hull,prism
STAMP='270101_1216'

def profile(floor=None):
    right=[(3.15,12.95),(4.58,14.40)]
    if floor is None:
        right.extend([(4.58,21.28),(2,21.70)])
        tip=[(0,21.80)]
    else:
        right.append((4.58,floor))
        tip=[]
    return right+tip+[(-x,z)for x,z in reversed(right)]

def radial_minimum(points):
    """Closest projected housing point to axis of rotation, ignoring Y."""
    a=np.unique(points[:,[0,2]],axis=0)
    hull2=ConvexHull(a)
    if np.all(hull2.equations[:,2]<=0):return 0.
    p=a[hull2.vertices]
    d=np.roll(p,-1,axis=0)-p
    u=np.clip(-(p*d).sum(1)/(d*d).sum(1),0.,1.)
    return float(np.linalg.norm(p+u[:,None]*d,axis=1).min())

def swept_clearance(vertices,scene):
    """Conservative separation bounds over an entire revolution and all actuator phases."""
    rmax=float(np.linalg.norm(vertices[:,[0,2]],axis=1).max())
    assert abs(rmax-21.80)<1.e-6
    ya,yb=min(vertices[:,1]),max(vertices[:,1])
    margins={}
    for j,(kind,pts) in enumerate(scene):
        if kind=='drum':continue
        w=np.array(pts)
        if kind in ('gl','gr'):
            # Both rigid and spring joint axes are parallel to x.
            gap=w[:,2].min()-rmax
        elif kind in ('ly','ry'):
            gap=ya-w[:,1].max()-2.7
        else:
            assert kind=='fixed'
            axial=max(0.,w[:,1].min()-yb,ya-w[:,1].max())
            radial=max(0.,radial_minimum(w)-rmax)
            gap=np.hypot(axial,radial)
        assert gap>.10,(j,kind,gap)
        margins.setdefault(kind,[]).append((float(gap),j))
    assert sum(map(len,margins.values()))+9==len(scene)
    return dict(max_radius_mm=rmax,minimum_gap_bounds_mm={k:min(v)[0] for k,v in margins.items()},
                checked_non_rotor_solids=sum(map(len,margins.values())),
                closest_non_rotor_geom={k:min(v)[1]for k,v in margins.items()})
def rotor_solids():
    data=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
    ans={}
    for obj in data:
        if not obj['rotor']:continue
        i=obj['id'];v=np.array(obj['vertices'])
        if i in (125,129):
            # Match the exact cylinders substituted by Scene.track().
            ans[i]=cq.Solid.makeCylinder(22.,2.425,(0,v[:,1].min(),0),(0,1,0))
        else:ans[i]=hull(v)
    assert set(ans)==set(range(121,130))
    return ans
class Insert:
    def __init__(self,L,W,T):
        self.dims=[L,W,T]
        self.face=-12.375+L+1.20
        self.floor=np.sqrt(21.80**2-4.58**2)-T-.55
        if min(self.dims)<=0 or not -12.2<self.face<12.375 or not 14.40<self.floor<21.28:
            raise ValueError('No valid shelf with the requested envelope')
        self.core=prism(self.face,12.375,profile())
        self.shelf=prism(-12.20,self.face,profile(self.floor))
    def build(self,scene,rotor,fixed):
        assert abs(fixed['front_y_mm']-self.face)<1.e-6
        p=np.vstack([self.shelf,self.core])
        result=swept_clearance(p,scene)
        block=np.vstack(list(fixed['parts'].values()))
        gap=block[:,2].min()-result['max_radius_mm']
        assert gap>3.6499
        a,b=hull(self.shelf),hull(self.core)
        solid=a.fuse(b).clean()
        assert solid.isValid()and len(solid.Solids())==1
        assert abs(a.Volume()+b.Volume()-solid.Volume())<1e-5
        distances={i:solid.distance(o) for i,o in rotor.items()}
        volumes={i:abs(solid.intersect(o).Volume())for i,o in rotor.items()}
        assert max(volumes.values())<1.e-6,volumes
        assert {i for i,x in distances.items()if x<1.e-5}=={121,129},distances
        assert abs(distances[125]-.175)<1.e-5
        verts,faces=solid.tessellate(.002,.05)
        stl=trimesh.Trimesh(np.array([x.toTuple()for x in verts]),faces).export(file_type='stl')
        m=trimesh.load(io.BytesIO(stl),file_type='stl')
        assert m.is_volume and m.is_watertight and m.is_winding_consistent and m.body_count==1
        assert np.all(m.area_faces>1e-10)
        assert abs(m.volume/solid.Volume()-1)<1.e-5
        assert np.allclose(m.bounds,[[-4.58,-12.20,12.95],[4.58,12.375,21.80]],atol=1.e-5,rtol=0)
        # Cross sections must preserve the step. One convex hull for the entire L would fill it.
        cuts={}
        for where,y,expected in [('shelf',(-12.2+self.face)/2,profile(self.floor)),('end',(self.face+12.375)/2,profile())]:
            lines=trimesh.intersections.mesh_plane(m,[0,1,0],[0,y,0])
            vv=lines.reshape(-1,3)[:,[0,2]]
            delta=np.linalg.norm(np.array(expected)[:,None]-vv[None],axis=2).min(1)
            assert max(delta)<1.e-5 and abs(ConvexHull(vv).volume-ConvexHull(expected).volume)<1.e-4
            cuts[where]=float(max(delta))
        result.update(nominal_blank_mm=self.dims,face_mm=self.face,shelf_top_mm=self.floor,
            nominal_throat_length_mm=self.face+12.375,shelf_run_mm=self.face+12.2,
            stationary_block=fixed['file'],stationary_block_gap_bound_mm=gap,rotor_distances_mm=distances,
            rotor_intersection_mm3=volumes,nominal_contacts=[121,129],watertight=True,solid_count=1,
            triangles=len(m.faces),volume_mm3=float(m.volume),section_errors_mm=cuts,
            end_vertices_mm=self.core.tolist(),shelf_vertices_mm=self.shelf.tolist())
        return stl,result

if __name__=='__main__':
    py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    scene=json.loads(subprocess.check_output([py,'-B',HERE.parent/'throat_block_270101_1213.py','--fixture']))
    rotor=rotor_solids()
    fixed=json.loads((HERE.parent/'validation_270101_1213.json').read_text())
    files={};report=[]
    for label,dims,support in zip(('round9','triangle15'),[(9.,9.,3.6),(15.,7.,4.4)],fixed,strict=True):
        raw,q=Insert(*dims).build(scene,rotor,support)
        name=f'plug_{label}_{STAMP}.stl'
        files[name]=raw
        report.append(dict(file=name,**q))
        print(label,q['shelf_top_mm'],q['rotor_distances_mm'],q['minimum_gap_bounds_mm'])
    files[f'plug_checks_{STAMP}.json']=json.dumps(report,indent=2).encode()
    for name,raw in files.items():
        f=HERE/name
        if not f.exists():f.open('xb').write(raw)
        assert f.read_bytes()==raw
