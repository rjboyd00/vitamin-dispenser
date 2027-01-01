"""A fit witness, not a prediction of six discharges. Use the real tapered jaws and close the blade."""
from rollers_270101_1135 import *
import rig_261231_1935 as catalog13
import itertools,copy,json,mujoco as mj
from record_270101_1146 import surface
folder=Path(__file__).resolve().parent
def checkfit(kit,tablet,nx,nz,rep=602):
    q=getrig(rollers[0],AXES[0],kit,'last2',rep,125)
    doc=ET.fromstring(q.xml)
    world=doc.find('worldbody')
    bodies=[world.find("body[@name='p%d']"%i)for i in range(2)]
    for b in bodies:world.remove(b)
    ref=lib.cases[tablet]
    mesh=lib.vertices(ref['id']).astype(float)
    mesh-=.5*(mesh.max(0)+mesh.min(0))
    # The library stores width, thickness, and length in local x, y, and z.
    pts=mesh[:,[0,2,1]]*[1,1,-1]
    w,l,h=np.ptp(pts,axis=0)
    assert np.allclose([l,w,h],[ref[k]for k in ('length_mm','width_mm','thickness_mm')],atol=.001)
    g=ET.SubElement(doc.find('asset'),'mesh',name='witness')
    save(g,pts)
    p=q.pocket
    dz=(p.H-h*nz)/(nz+1);dy=(p.L-l*nx)/(nx+1)
    coords=[]
    for j,(iy,iz) in enumerate(itertools.product(range(nx),range(nz))):
        body=copy.deepcopy(bodies[0]);body.set('name',f'p{j}')
        geom=body.find('geom');geom.set('mesh','witness');geom.set('name',f'geom{j}');geom.set('mass',str(ref['mass_g']));world.append(body)
        coords.append([0,(l+dy)*iy+dy+l/2,(h+dz)*iz+dz+h/2])
    count=len(coords)
    m=mj.MjModel.from_xml_string(ET.tostring(doc,encoding='unicode'));d=mj.MjData(m)
    carrier=m.body('cassette')
    idx=carrier.id
    qpos=d.qpos[-7*count:].reshape(count,7)
    qpos[:,:3]=carrier.pos+np.array(coords)@native.plan.rotation(carrier.quat).T
    qpos[:,3:]=carrier.quat
    hardware=range(m.ngeom-count);pills=range(m.ngeom-count,m.ngeom)
    blade=m.geom('blade').id
    assert m.jnt_bodyid[6]==m.geom_bodyid[blade]
    groups=[*itertools.product(pills,hardware)]
    pair=list(itertools.combinations(pills,2))
    minimum=99.;between=99.;at='';blade_min=99.;poses=[]
    for step in range(101):
        d.qpos[6]=-(p.H-.10)*step/100
        mj.mj_forward(m,d)
        assert d.ncon==0,(step,d.ncon)
        if step==0 or step==100:
            for a,b in groups:
                distance=mj.mj_geomDistance(m,d,a,b,50.,None)
                if minimum>distance:minimum=distance;at=m.geom(b).name
            if pair:between=min(between,*[mj.mj_geomDistance(m,d,a,b,40.,None)for a,b in pair])
        blade_min=min(blade_min,*[mj.mj_geomDistance(m,d,a,blade,50.,None)for a in pills])
        poses.append([step*5,np.column_stack((d.xpos,d.xquat)).round(6).tolist()])
    assert min(blade_min,minimum,between)>.01
    geoms=[]
    for j in range(m.ngeom):
        g=m.geom(j)
        if g.name not in ('roof','stop','side1','side-1','blade','floor','shoe')and j not in pills:continue
        verts,f=surface(m,j)
        geoms.append(dict(name=g.name,b=int(g.bodyid[0]),v=verts,f=f))
    meta=dict(kit=kit,tablet=tablet,repeat=rep,copies=count,box_nominal=catalog13.reference(kit)[3].tolist(),
              box_as_simulated=[p.L,p.W,p.H],tablet_LWH=[l,w,h],min_hardware_mm=minimum,limiting=at,
              min_pill_mm=between if pair else None,min_blade_mm=blade_min,closed_blade_travel=p.H-.10,steps=101,local_centres=coords)
    return meta,dict(geoms=geoms,frames=poses,origin=carrier.pos.tolist(),quat=carrier.quat.tolist(),meta=meta)
if __name__=='__main__':
    trials=[(2074,2074,1,1),(3661,3661,1,1),(3661,2074,2,3)]
    results=[];views=[]
    for r in [602,601,603]:
        for setting in trials:
            meta,run=checkfit(*setting,rep=r);results.append(meta)
            print(r,setting,meta['min_hardware_mm'],meta['min_pill_mm'],meta['min_blade_mm'])
            if r==602:views.append(run)
    with (folder/'witness_270101_1210.json').open('x')as f:json.dump(results,f,indent=1)
    with gzip.open(folder/'fit_270101_1210.json.gz','xt')as f:json.dump(views,f,separators=(',',':'))

