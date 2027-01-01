"""Stationary stock-fork bench blocks, mm. Run with the local Isetta interpreter."""
from pathlib import Path
import os,sys,subprocess,itertools,json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SIGN=np.array(list(itertools.product([-1,1],repeat=3)))

def read_scene():
    sys.path.insert(0,str(ROOT/'flow'))
    from fixture_261231_1615 import Scene,Design,mj
    scenes=[]
    for style in ['rigid','spring']:
        fixture=Scene(Design('line','wing','stock','stock',style),[],None)
        m,d=fixture.model,fixture.data
        mj.mj_forward(m,d)
        assert np.allclose(m.joint('drum').axis,[0,1,0])
        assert np.allclose(m.joint('gl').axis,[1,0,0]) and np.allclose(m.joint('gr').axis,[-1,0,0])
        rows=[]
        for j in range(m.ngeom):
            g=m.geom(j)
            body=int(g.bodyid[0])
            name=m.joint(m.body_jntadr[body]).name if m.body_jntadr[body]>=0 else 'fixed'
            if g.type[0]==mj.mjtGeom.mjGEOM_BOX:pts=SIGN*g.size
            elif g.type[0]==mj.mjtGeom.mjGEOM_MESH:
                index=g.dataid[0]
                offset=m.mesh_vertadr[index]
                pts=m.mesh_vert[offset:offset+m.mesh_vertnum[index]]
            else:
                assert g.type[0]==mj.mjtGeom.mjGEOM_CYLINDER and name=='drum'
                assert g.size[0]==22 and np.allclose(abs(d.geom_xmat[j].reshape(3,3)[:,2]),[0,1,0])
                # Exact maximum radius of each circular end disc about its drive axis.
                assert np.allclose(d.geom_xpos[j,[0,2]],0)
                pts=np.array([[22,0,0],[-22,0,0]])
            v=pts@d.geom_xmat[j].reshape(3,3).T+d.geom_xpos[j]
            rows.append([name,v.tolist()])
        scenes.append(rows)
    assert scenes[0]==scenes[1]
    print(json.dumps(scenes[0]))

if __name__=='__main__'and '--fixture'in sys.argv:
    read_scene()
    sys.exit()

from scipy.spatial import ConvexHull
from scipy.optimize import linprog
import cadquery as cq
import trimesh
import io
STAMP='270101_1213'
def box(x,y,z):return np.array(list(itertools.product(x,y,z)),float)
def prism(front,back,poly):
    return np.array([[x,y,z]for y in (front,back)for x,z in poly],float)

def hull(v):
    faces=[]
    ch=ConvexHull(v)
    for idx,n in zip(ch.simplices,ch.equations):
        pts=v[idx]
        a,b,c=pts
        if np.cross(b-a,c-a)@n[:3]<0:pts=pts[::-1]
        wire=cq.Wire.makePolygon([cq.Vector(*p)for p in pts],close=True)
        faces.append(cq.Face.makeFromWires(wire))
    solid=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
    assert solid.isValid()and abs(solid.Volume()-ch.volume)<1.e-5
    return solid

class Block:
    def __init__(self,length,extra=1.2):
        self.length=length
        self.free=length+extra
        self.front=f=-12.375+self.free
        self.rear=b=12.375
        if length<=0 or extra<0 or b-f<4.:raise ValueError('Require positive length, nonnegative clearance and at least 4 mm of block')
        self.parts=dict(
            core=box([-4.575,4.575],[f,b],[25.45,37]),
            flare=prism(f,b,[(-4.575,37),(4.575,37),(15.70,52),(-15.70,52)]),
            left=box([-21,-14],[f+.5,b],[52,54.4]),
            right=box([14,21],[f+.5,b],[52,54.4]),
            back=box([-6,6],[9.975,b],[52,88.25]),
            bridge=box([-6,6],[9.975,19.375],[88.25,90.65]),
            catch=box([-6,6],[16.975,19.375],[77,88.25]))
    def validate(self,scene):
        p=np.vstack(list(self.parts.values()))
        assert np.isclose(p[:,1].min(),self.front)
        # Swept solids cover every point from above the tallest end plate to seated.
        sweeps={k:np.vstack([v,v+[0,0,100.]])for k,v in self.parts.items()}
        moving={};touch=[];overlap=0.;fixed=0
        for j,(joint,verts) in enumerate(scene):
            w=np.array(verts)
            if joint!='fixed':
                if joint=='drum':gap=p[:,2].min()-np.linalg.norm(w[:,[0,2]],axis=1).max()
                elif joint in ('gl','gr'):gap=p[:,2].min()-w[:,2].max()
                else:
                    assert joint in ('ly','ry')
                    gap=self.front-w[:,1].max()-2.7
                moving[joint]=min(moving.get(joint,np.inf),float(gap))
                assert gap>.5999,(joint,gap)
                continue
            fixed+=1
            for name,v in sweeps.items():
                if np.any((w.max(0)<v.min(0)-.0001)|(v.max(0)<w.min(0)-.0001)):continue
                eq=np.vstack([ConvexHull(w).equations,ConvexHull(v).equations])
                # Radius of the largest common inscribed sphere. Negative separates.
                sol=linprog([0,0,0,-1],np.c_[eq[:,:3],np.ones(len(eq))],-eq[:,3],bounds=(None,None),method='highs')
                assert sol.success and sol.x[-1]<.00001,(name,j,sol.message,sol.x)
                if sol.x[-1]>-.00001:
                    assert name in ('left','right')and abs(w[:,2].max()-52)<.00001
                    touch.append([name,j])
                overlap=max(overlap,float(sol.x[-1]))
        assert len(touch)==2 and len(moving)==5
        return dict(scene_geoms=len(scene),stationary_geoms=fixed,vertical_insertion_mm=100,
                    shared_inradius_mm=overlap,intended_saddle_contacts=touch,
                    minimum_motion_gap_bounds_mm=moving,side_clearance_horizontal_mm=.300,
                    side_clearance_normal_at_flare_mm=.30/np.hypot(1,11.125/15),
                    hook_wall_play_total_mm=.60,hook_top_clearance_mm=.25)
    def export(self,scene,label):
        checks=self.validate(scene)
        pieces=[hull(v)for v in self.parts.values()]
        obj=pieces[0].fuse(*pieces[1:]).clean()
        assert obj.isValid()and len(obj.Solids())==1
        assert abs(obj.Volume()-sum(o.Volume()for o in pieces))<1e-5
        verts,faces=obj.tessellate(.002,.05)
        stl=trimesh.Trimesh(np.array([x.toTuple()for x in verts]),faces).export(file_type='stl')
        mesh=trimesh.load(io.BytesIO(stl),file_type='stl')
        assert mesh.is_volume and mesh.body_count==1 and mesh.is_watertight and mesh.is_winding_consistent
        assert abs(mesh.volume-obj.Volume())/obj.Volume()<1e-5
        assert np.allclose(mesh.bounds,[[-21,self.front,25.45],[21,19.375,90.65]],atol=1e-5,rtol=0)
        x,y,z=mesh.center_mass
        assert abs(x)<16 and self.front+.5<y<12.375
        name=f'block_{label}_{STAMP}.stl'
        checks.update(file=name,front_y_mm=self.front,entrance_y_mm=-12.375,nominal_free_mm=self.free,
                      blocked_depth_mm=self.rear-self.front,length_mm=self.length,bounds_mm=mesh.bounds.tolist(),
                      uniform_centroid_mm=mesh.center_mass.tolist(),volume_mm3=mesh.volume,triangles=len(mesh.faces),
                      watertight=True,parts={k:v.tolist()for k,v in self.parts.items()})
        return {name:stl},checks

def build():
    py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    scene=json.loads(subprocess.check_output([py,'-B',Path(__file__).resolve(),'--fixture']))
    rows=[];files={}
    for name,L in [('round9',9.),('triangle15',15.)]:
        output,info=Block(L).export(scene,name)
        files.update(output);rows.append(info)
    files[f'validation_{STAMP}.json']=json.dumps(rows,indent=2).encode()
    for name,data in files.items():
        target=HERE/name
        if not target.exists():target.open('xb').write(data)
        assert target.read_bytes()==data,name
    print(json.dumps([{k:v for k,v in r.items()if k!='parts'}for r in rows],indent=1))
if __name__=='__main__':build()
