"""Captured tongue concept, mm. Build in a new folder, preserve previous revisions."""
import os,sys,json,subprocess,itertools,io
from pathlib import Path
import numpy as np
import cadquery as cq
from scipy.spatial import ConvexHull
import trimesh
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)

HERE=Path(__file__).resolve().parent
SPACERS=HERE.parent/'spacers_270101_1211'
sys.path[:0]=[str(SPACERS),str(SPACERS/'plugs_270101_1216')]
from plug_270101_1216 import Insert,hull,ROOT,radial_minimum
STAMP='270101_1228'
Z=8.70
FWD=-10.8
AFT=9.2
R=1.60
COLORS=dict(rotor='7995AA',insert='EF8439',bolt='216A81',nut='145360',shaft='8B7560',upper='11847D')

def single(shape):
    shape=shape.clean()
    assert shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0
    return shape.Solids()[0]
def box(x,y,z):
    return cq.Solid.makeBox(x[1]-x[0],y[1]-y[0],z[1]-z[0],(x[0],y[0],z[0]))
def cylinder(radius,a,b,z=0):
    return cq.Solid.makeCylinder(radius,b-a,(0,a,z),(0,1,0))
def profile(xz,a,b):
    return cq.Workplane('XZ',origin=(0,b,0)).polyline(xz).close().extrude(b-a).val()
def hexagon(af,a,b):
    r=af/np.sqrt(3)
    return profile([(r*np.cos(q),Z+r*np.sin(q))for q in np.arange(6)*np.pi/3],a,b)
def key(a,b,gap=0.):
    return cylinder(5.5+gap,a,b).cut(box([-8,8],[a-1,b+1],[4.2+gap,12])).clean()
def drive():
    return single(key(-15,15).fuse(cylinder(4,-20.7,35)).cut(box([-6,6],[24,37],[3,7])))
def machine():
    # Stock 121 and 122–124 inner faces. Use a smooth outer turned diameter.
    top=4.8+(24-18.561)*(.93519941/(21.23929021-18.561))
    edge=[(3.355,12.95),(4.80,14.395),(4.80,18.561),(top,24)]
    pocket=profile(edge+[(-x,z)for x,z in reversed(edge)],-12.375,12.375)
    well=box([-2.90,2.90],[-6.2,6.2],[5.65,13.5])
    blind=cylinder(3.05,-16,FWD,Z)
    socket=hexagon(5.90,AFT,16)
    bore=cylinder(R,-16,16,Z)
    body=cylinder(22,-14.8,14.8).cut(pocket,key(-16,16,.15),well,bore,blind,socket)
    return single(body)
def tongue():
    a,b,c=2.70,6.0,.4
    points=[(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
    return cq.Workplane('XY',origin=(0,0,5.90)).polyline(points).close().extrude(12.95-5.90).val()
def plug(dims):
    v=Insert(*dims)
    v.core[v.core[:,1]>12.37,1]=12.175
    upper=single(hull(v.core).fuse(hull(v.shelf)))
    return single(upper.fuse(tongue()).cut(cylinder(R,-20,20,Z))),v
def hardware():
    # Simplified nominal hardware envelopes. No helical thread geometry.
    bolt=cylinder(2.75,FWD-3.,FWD,Z).fuse(cylinder(1.50,FWD,FWD+25.,Z))
    bolt=single(bolt.cut(hexagon(2.60,FWD-3.2,FWD-1.5)))
    nut=single(hexagon(5.50,AFT,AFT+4.).cut(cylinder(1.50,AFT-1,AFT+5,Z)))
    return dict(bolt=bolt,nut=nut,shaft=drive())
def nominal_fit(items):
    vals={}
    for i,j in itertools.combinations(items,2):
        a,b=items[i],items[j]
        d=a.distance(b)
        vol=abs(a.intersect(b).Volume())if d<1e-7 else 0.
        assert vol<1.e-5,(i,j,d,vol)
        vals[i+'_'+j]=round(float(d),6)
    return vals
def no_overlap(shape,objects):
    for key,obj in objects.items():
        assert abs(shape.intersect(obj).Volume())<1.e-5,key
def drill_access(rotor,insert,shaft):
    # Open bench, rotor removed. Continuous parallel tool/hardware sweeps.
    thread=cylinder(1.50,-60,FWD+25,Z)
    head=cylinder(2.75,-60,FWD,Z)
    nut=hexagon(5.50,AFT,60)
    tool=hexagon(2.50,-60,FWD-1.51)
    for object_ in (head,nut,thread,tool):no_overlap(object_,dict(rotor=rotor,insert=insert,shaft=shaft))
    no_overlap(tool,dict(bolt=hardware()['bolt']))
    # Keyed shaft withdrawal through the end: journal radius fits through the flat.
    sleeve=key(-65,65)
    no_overlap(sleeve,dict(rotor=rotor,insert=insert))
    # The stock cheeks open upwards, the insert is never wider than ±4.58.
    # A box expanded up to the top of the bore bounds the vertical tongue sweep.
    lift=box([-2.70,2.70],[-6,6],[5.9,55])
    no_overlap(lift,dict(rotor=rotor,shaft=shaft))
    # Every vertical line through the insert's top part is bounded below by the
    # lower chamfer. Extend these lines to a common top over the whole run.
    pl=[(3.15,12.95),(4.58,14.40),(4.58,56),(-4.58,56),(-4.58,14.40),(-3.15,12.95)]
    swept=profile(pl,-12.20,12.175)
    no_overlap(swept,dict(rotor=rotor,shaft=shaft))
    return dict(thread_tip_recess_mm=14.8-(FWD+25.),head_recess_mm=14.8+FWD-3.,
                nut_recess_mm=14.8-AFT-4.,nominal_thread_extension_mm=FWD+25.-AFT-4.,
                bore_radial_mm=R-1.50,socket_driver_flat_gap_mm=.05,
                tongue_side_end_mm=.2,tongue_bottom_mm=.25,key_well_to_shaft_bore_mm=5.65-4.35,
                head_to_shaft_bore_web_mm=Z-3.05-4.35,head_to_tablet_floor_web_mm=12.95-Z-3.05,
                nut_to_shaft_bore_web_mm=Z-2.95-4.35,nut_to_tablet_floor_web_mm=12.95-Z-2.95,
                nut_corners_mm=5.50/np.cos(np.pi/6),nut_pocket_across_flats_mm=5.90,
                tongue_side_web_mm=2.70-R,tongue_lower_web_mm=Z-R-5.90)
def stock_limits():
    py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    scene=json.loads(subprocess.check_output([py,'-B',SPACERS/'throat_block_270101_1213.py','--fixture']))
    margins={};endplates=[];rails=[];corrections=[]
    for k,(kind,p) in enumerate(scene):
        if kind=='drum':continue
        v=np.array(p)
        if kind in ['gl','gr']:d=v[:,2].min()-22
        elif kind in ['ly','ry']:d=-14.8-v[:,1].max()-2.7
        else:
            dy=max(0,v[:,1].min()-14.8,-14.8-v[:,1].max())
            dr=max(0,radial_minimum(v)-22)
            d=np.hypot(dr,dy)
            if dr==0 and abs(d-.40)<.001:endplates.append(k)
            if d<.395:
                assert np.allclose(v.min(0)[1:],[-73.2,-1]) and np.allclose(v.max(0)[1:],[-12.675,88])
                raw=hull(v)
                rim=cylinder(22,-14.8,-12.375)
                delta=raw.intersect(rim).Volume()
                assert delta>1.
                s=1 if v[:,0].mean()>0 else -1
                # Notch only the lower tip. Remaining rail stock is behind the drum or outside R23.
                notch=box(sorted([15.5*s,20.5*s]),[-15.40,-12.0],[-2.,17.])
                relieved=single(raw.cut(notch))
                d=relieved.distance(cylinder(22,-14.8,14.8))
                assert abs(d-.6)<1e-5
                rails.append(k)
                corrections.append(dict(stock_id=68 if s<0 else 94,raw_overlap_mm3=delta,modified_gap_mm=d,
                                        remove_y=[-15.4,-12.675],remove_z=[-1,17]))
                assert relieved.Volume()>0
        assert d>.395,(kind,k,d)
        margins.setdefault(kind,[]).append((float(d),k))
    assert len(endplates)==2 and len(rails)==2
    # The engine's solid plate proxies have no shaft holes. Check journal cutouts
    # separately from radial rotor clearances, with an explicit physical assumption.
    shaft=drive()
    plates={}
    for s in [-1,1]:
        a,b=sorted([s*15.2,s*19.2])
        blank=box([-31,31],[a,b],[-31,24 if s<0 else 52])
        assert shaft.intersect(blank).Volume()>1.
        plates[str(s)]=blank.cut(cylinder(4.1,a-1,b+1))
        assert abs(plates[str(s)].distance(shaft)-.1)<1e-5
    return dict(envelope_min_mm={k:min(v)[0] for k,v in margins.items()},
                stationary_without_endplates_mm=min(d for d,k in margins['fixed']if k not in endplates),
                required_rail_reliefs=corrections,endplate_proxy_indices=endplates,journal_cutout_diameter_required_mm=8.2,
                journal_radial_mm=.10,shaft_shoulder_to_plate_mm=.2)
def print_part(name,obj):
    step=HERE/(name+'_'+STAMP+'.step')
    stl=step.with_suffix('.stl')
    assert not step.exists()and not stl.exists()
    obj.exportStep(str(step))
    cad=single(cq.importers.importStep(str(step)).val())
    assert abs(cad.Volume()-obj.Volume())<.0001
    v,f=cad.tessellate(.004,.045)
    raw=trimesh.Trimesh(np.array([p.toTuple()for p in v]),f).export(file_type='stl')
    m=trimesh.load(io.BytesIO(raw),file_type='stl')
    assert m.is_volume and m.is_winding_consistent and m.is_watertight and m.body_count==1
    assert abs(m.volume/obj.Volume()-1.)<.001
    stl.open('xb').write(raw)
    return dict(cad_volume_mm3=cad.Volume(),stl_volume_mm3=m.volume,stl_faces=len(m.faces),bounds_mm=m.bounds.tolist(),
                watertight=True,single_solid=True)
def assembly(name,geo):
    a=cq.Assembly(name='retained')
    p=HERE/(name+'_'+STAMP+'.step')
    assert not p.exists()
    for key,obj in geo.items():
        color=cq.Color(*[c/255 for c in bytes.fromhex(COLORS[key])])
        a.add(obj,name=key,color=color)
    a.export(str(p))
    got={n.split('/')[-1]:obj.moved(loc)for obj,n,loc,col in cq.Assembly.load(str(p))}
    assert set(got)==set(geo)and all(abs(got[k].Volume()-geo[k].Volume())<1.e-4 for k in geo)
    nominal_fit(got)
def make(save=False):
    common=machine()
    data=dict(motion=stock_limits(),variants={})
    designs={}
    for n,dims in [('round9',(9.,9.,3.6)),('triangle15',(15.,7.,4.4))]:
        ins,meta=plug(dims)
        parts=dict(rotor=common,insert=ins,**hardware())
        distances=nominal_fit(parts)
        assert abs(distances['rotor_shaft']-.15)<1e-5
        assert distances['insert_bolt']>=.09999
        access=drill_access(common,ins,parts['shaft'])
        assert access['nut_corners_mm']>5.90
        # Nominal tablet envelope centered on the shortened opening, resting on shelf.
        L,W,T=dims
        nominal=box([-W/2,W/2],[-11.775,-11.775+L],[meta.floor,meta.floor+T])
        no_overlap(nominal,parts)
        radius=np.hypot(W/2,meta.floor+T)
        assert radius<21.8
        data['variants'][n]=dict(face_y_mm=meta.face,floor_top_mm=meta.floor,blank_radius_mm=radius,
            distances_mm=distances,access=access,fastener_inside_22mm=all(
            np.hypot(3.25,Z+3.25)<22 and s.BoundingBox().ymin>-14.80 and s.BoundingBox().ymax<14.80
              for s in (parts['bolt'],parts['nut'])))
        designs[n]=parts
    if save:
        data['body_mesh']=print_part('common_rotor',common)
        for n,parts in designs.items():
            data['variants'][n]['mesh']=print_part('tongue_'+n,parts['insert'])
            assembly('assembly_'+n,parts)
        with (HERE/f'checks_{STAMP}.json').open('x')as f:json.dump(data,f,indent=2)
    print(json.dumps(data,indent=1))
    return designs
if __name__=='__main__':make('--save'in sys.argv)
