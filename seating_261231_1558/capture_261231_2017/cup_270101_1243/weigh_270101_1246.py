"""Passive, lift-out weigh cup in the line-wing-stock coordinate frame. All lengths mm."""
from pathlib import Path
import sys, subprocess, json, io
from dataclasses import dataclass
from itertools import combinations
import numpy as np
import cadquery as cq
import trimesh
from OCP.BOPAlgo import BOPAlgo_Options
from scipy.spatial.distance import pdist

BOPAlgo_Options.SetParallelMode_s(False)
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'library'))
from catalog_261231_1610 import Catalog

STAMP='270101_1246'
def box(x,y,z):
    return cq.Solid.makeBox(x[1]-x[0],y[1]-y[0],z[1]-z[0],(x[0],y[0],z[0]))
def rectangle(a,b,c,d):
    return box((-a,a),(-b,b),(c,d))
def solid(s):
    s=s.clean()
    assert s.isValid() and len(s.Solids())==1 and s.Volume()>0
    return s.Solids()[0]
def clear(items):
    distances={}
    for a,b in combinations(items,2):
        x,y=items[a],items[b]
        d=x.distance(y)
        if d<1.e-6:assert abs(x.intersect(y).Volume())<1.e-5,(a,b)
        distances[f'{a}_{b}']=round(d,6)
    return distances
def save_part(name,part):
    step=HERE/f'{name}_{STAMP}.step'
    stl=step.with_suffix('.stl')
    assert not step.exists() and not stl.exists()
    part.exportStep(str(step))
    restored=solid(cq.importers.importStep(str(step)).val())
    assert abs(restored.Volume()-part.Volume())<1.e-5
    v,f=restored.tessellate(.002,.04)
    xyz=np.array([p.toTuple() for p in v])
    xyz[:,2]-=xyz[:,2].min()  # print files are on the bed, STEP uses machine coordinates
    raw=trimesh.Trimesh(xyz,f).export(file_type='stl')
    m=trimesh.load(io.BytesIO(raw),file_type='stl')
    assert m.is_watertight and m.is_volume and m.is_winding_consistent and m.body_count==1
    assert np.isclose(m.volume,part.Volume(),rtol=1.e-5) and m.bounds[0,2]==0
    stl.open('xb').write(raw)
    return dict(volume_mm3=part.Volume(),faces=len(m.faces),print_size_mm=m.extents.tolist(),watertight=True)
def save_assembly(items,tag):
    colors=dict(cup='1C8986',liner='8CD7C4',pan='61778A',seat='E29539',tape='C1771A',
                wall_L='A9BECB',wall_R='A9BECB',back='BBCBD3',front='BBCBD3',sweep='596C7B')
    ass=cq.Assembly(name='weigh_reference')
    for name,item in items.items():
        ass.add(item,name=name,color=cq.Color(*[n/255 for n in bytes.fromhex(colors[name])]))
    path=HERE/f'cup_reference{tag}_{STAMP}.step'
    assert not path.exists()
    ass.export(str(path))
    got={n.split('/')[-1]:s.moved(loc)for s,n,loc,col in cq.Assembly.load(str(path))}
    assert set(got)==set(items)
    assert all(got[k].isValid() and abs(got[k].Volume()-items[k].Volume())<1.e-4 for k in got)
    clear(got)

def data():
    # Mounted solid locations, stock line with wings and either rigid or spring gates.
    py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    script=HERE.parent/'spacers_270101_1211/throat_block_270101_1213.py'
    scene=json.loads(subprocess.check_output([py,'-B',script,'--fixture']))
    raw=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
    return scene,{o['id']:np.asarray(o['vertices']) for o in raw}
def housing(rows):
    # Only the bottom portion of each end plate is shown. Keep actual solid outlet side cheeks.
    parts={}
    for k,num in [('wall_L',93),('wall_R',119),('back',56),('front',57)]:
        p=rows[num]
        assert len(p)==8 and all(len(np.unique(x))==2 for x in p.T)
        l,h=p.min(0),p.max(0)
        if num in (56,57):h[2]=-21.3834044
        parts[k]=box(*zip(l,h))
    assert abs(parts['wall_L'].distance(parts['wall_R'])-14)<1e-5
    assert abs(parts['front'].distance(parts['back'])-30.4)<1e-5
    # The entire R22 swept volume includes rocking, release, and return positions.
    parts['sweep']=cq.Solid.makeCylinder(22,29.6,(0,-14.8,0),(0,1,0))
    return parts

@dataclass(frozen=True)
class Cup:
    floor:float=-58
    top:float=-35
    lift:float=1.5
    pull:float=64
    @property
    def base(self):return self.floor-3
    def boxes(self):
        f=self.floor
        return dict(bottom=[[-19.6,19.6],[-24.6,24.6],[self.base,f]],
            left=[[-19.6,-18],[-24.6,24.6],[f,self.top]],
            right=[[18,19.6],[-24.6,24.6],[f,self.top]],
            near=[[-18,18],[-24.6,-23],[f,self.top]],
            far=[[-18,18],[23,24.6],[f,self.top]])
    def parts(self):
        f,b=self.floor,self.base
        blank=rectangle(19.6,24.6,b,self.top)
        def shell(floor):return solid(blank.cut(rectangle(18,23,floor,self.top+1)))
        def ring(a,c):return solid(rectangle(22,27,a,c).cut(rectangle(20,25,a-1,c+1)))
        return dict(rigid=shell(f),cup=shell(f-1),liner=rectangle(18,23,f-1,f),
            seat=ring(b+.20,b+1),tape=ring(b,b+.20),pan=rectangle(24,29,b-3,b))
    def verify(self,scene,rows,diam):
        p=self.parts()
        # Two realisations of the same five contact boxes. No tapered walls.
        boxes=[box(*xyz)for xyz in self.boxes().values()]
        contact=solid(boxes[0].fuse(*boxes[1:]))
        for a in (solid(p['cup'].fuse(p['liner'])),p['rigid']):
            assert a.cut(contact).Volume()<1.e-5 and contact.cut(a).Volume()<1.e-5
        source=housing(rows)
        items={**source,**{k:v for k,v in p.items()if k!='rigid'}}
        d=clear(items)
        assert d['cup_pan']==0 and d['cup_seat']==.4 and d['sweep_cup']>=13
        assert d['wall_L_cup']==4 and d['back_cup']==4
        # Old floor conflicts. Scene.track omits it, which is necessary for both the fall and cup.
        old=box(*zip(rows[120].min(0),rows[120].max(0)))
        clash=old.intersect(p['rigid']).Volume()
        assert clash>0
        # Continuous Z bounds cover even extreme stair and drum phases, irrespective of X and Y.
        minima={}
        for name,v in scene:
            pts=np.asarray(v)
            if name=='drum':z=-22
            else:z=float(pts[:,2].min())-(1.25 if name in ('ly','ry') else 0.)
            minima[name]=min(minima.get(name,np.inf),z)
        assert set(minima)=={'fixed','ly','ry','drum','gl','gr'}
        assert min(minima.values())==-31
        margin={k:v-self.top for k,v in minima.items()}
        # Sweep first upward, then sideways. The solid bounding box also covers any contents below
        # the rim. Optional finger gauges stay outside the front and back of the cup.
        b=self.base
        fixed={k:v for k,v in items.items()if k not in ('cup','liner')}
        up=rectangle(19.6,24.6,b,self.top+self.lift)
        out=box((-19.6,19.6+self.pull),(-24.6,24.6),(b+self.lift,self.top+self.lift))
        for test in (up,out):
            for obj in fixed.values():assert abs(test.intersect(obj).Volume())<1.e-5
        finger=[]
        for sign in (-1,1):
            flat=box((-10,10+self.pull),sorted([sign*24.6,sign*38.6]),(b+7,b+23+self.lift))
            finger.append(min(a.distance(flat)for a in fixed.values()))
        assert min(finger)>1
        assert np.isclose(out.distance(p['seat']),.50)
        assert np.isclose(out.distance(source['back']),2.5)
        end=p['rigid'].translate((self.pull,0,self.lift))
        assert end.BoundingBox().xmin>31 and end.BoundingBox().xmin>24
        # Full outlet projection remains inside the cup, even for 0.4 mm of seat play per side.
        clearances=[18-7,23-15.2]
        assert min(clearances)>.4
        fall=rectangle(7,15.2,self.floor,-31)
        for item in items.values():assert abs(item.intersect(fall).Volume())<1.e-5
        counts={}
        for label,dist in [('rim',self.top-self.floor),('lifted_frame',-31-self.floor-self.lift),
                           ('resting_frame',-31-self.floor)]:
            idx=np.flatnonzero(diam>dist+1.e-5)
            counts[label]=dict(gap_mm=dist,count=int(len(idx)),geometry_ids=idx.tolist())
        return dict(boxes_mm=self.boxes(),full_outlet_mm=[14,30.4],outlet_to_floor_mm=-31-self.floor,
            cup_gap_bounds_mm=margin,scene_geoms=len(scene),nominal_fit_mm=d,
            old_floor_intersection_mm3=clash,pan_top_mm=b,reference_pan_footprint_mm=[48,58],
            side_clearance_inside_locator_mm=.4,raised_seat_clearance_mm=out.distance(p['seat']),
            lift_mm=self.lift,pull_mm=self.pull,lifted_outlet_clearance_mm=out.distance(source['back']),
            hand_gauge_min_clearance_mm=min(finger),outlet_projection_margin_mm=clearances,
            max_catalog_chord_mm=diam.max(),geometries=len(diam),diameter_exceeds=counts,
            contact_boxes_match_both_solids=True),items
def run(save=False):
    scene,rows=data()
    lib=Catalog(extended=True)
    diam=np.array([pdist(lib.vertices(r['id'])).max() for r in lib.rows])
    reports={}
    for tag,z in [('',-58),('_deep',-68)]:
        study=Cup(z)
        report,items=study.verify(scene,rows,diam)
        if save:
            report['printed']={}
            for k,v in study.parts().items():
                name={'rigid':'tray_rigid','cup':'tray_recess','liner':'liner_template','seat':'locator'}.get(k)
                if not name or (tag and k in ('liner','seat')):continue
                report['printed'][name]=save_part(name+tag,v)
            save_assembly(items,tag)
        reports['deep' if tag else 'standard']=report
        print(z,report['cup_gap_bounds_mm'],{k:v['count']for k,v in report['diameter_exceeds'].items()})
    if save:
        with (HERE/f'fit_{STAMP}.json').open('x')as f:json.dump(reports,f,indent=2)
if __name__=='__main__':run('--save'in sys.argv)
