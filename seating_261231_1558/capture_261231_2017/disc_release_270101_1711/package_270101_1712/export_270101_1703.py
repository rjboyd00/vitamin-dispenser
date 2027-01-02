"""Export parts in print orientations and validate interchange files. Select a fresh output directory."""
from bench_270101_1701 import *
if not __debug__:raise RuntimeError("Run with Python checks enabled. Remove -O.")

def mesh_report(file,volume):
    m=trimesh.load(file,process=True)
    assert m.is_volume and m.is_watertight and m.is_winding_consistent,(file,m.is_volume,m.is_watertight,m.is_winding_consistent)
    assert m.body_count==1 and abs(m.volume-volume)<.002*volume
    assert abs(m.bounds[0,2])<.0001,(file,m.bounds)
    return dict(triangles=len(m.faces),watertight=bool(m.is_watertight),volume_mm3=float(m.volume),
                source_volume_mm3=float(volume),bounds_mm=m.extents.tolist(),connected_components=int(m.body_count))
def vertex_data(b):
    vertices=np.loadtxt(here/f'blank_vertices_{b.case}_270101_1702.csv',delimiter=',')
    assert np.allclose(np.ptp(vertices,axis=0),[b.L,b.W,b.T],atol=1e-4)
    return vertices
def stl_blank(b,output):
    mesh=trimesh.convex.convex_hull(vertex_data(b))
    mesh.apply_translation([0,0,-mesh.bounds[0,2]])
    mesh.export(output)
    return mesh_report(output,mesh.volume)
def seeded(b,mode):
    # Map length, width, and thickness into the loading pose at 0 degrees.
    Q=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
    if mode=='edge': Q=Q@np.array([[1,0,0],[0,0,-1],[0,1,0]])
    cloud=vertex_data(b)@Q.T
    r=b.mid-.17
    offsets={'edge':[-(b.T+.1)/2,(b.T+.1)/2],'solo':[0],'rider':[0,0]}[mode]
    return [cloud+[r+offset,0,.035-cloud[:,2].min()+(b.T+.06 if mode=='rider' and j==1 else 0)] for j,offset in enumerate(offsets)]
def load_checks(b,mode):
    res=[]
    for cloud in seeded(b,mode):
        xy=cloud[:,:2]
        # Continuous minimum distance on convex hull chords, angular extremes at vertices.
        from scipy.spatial import ConvexHull
        v=xy[ConvexHull(xy).vertices]
        dif=np.roll(v,-1,axis=0)-v
        f=np.clip(-np.sum(v*dif,axis=1)/(dif*dif).sum(axis=1),0.,1.)
        dmin=np.linalg.norm(v+f[:,None]*dif,axis=1).min()
        dmax=np.linalg.norm(xy,axis=1).max()
        alpha=np.radians(b.a)
        flank=(xy[:,0]*np.sin(alpha)-abs(xy[:,1])*np.cos(alpha)).min()
        res.append(dict(center_radial_start_mm=float((xy[:,0].max()+xy[:,0].min())*.5),
                    min_inner_mm=float(dmin-b.ri),min_outer_mm=float(42-dmax),
                    min_flank_mm=float(flank),height_mm=float(cloud[:,2].max())))
    return res
def coupons():
    part=box((-41,41),(-13,13),(0,7))
    for i,diam in enumerate([22.0,22.1,22.2]):
        x=(i-1)*27
        part=part.cut(cyl(diam/2,-1,8,x))
        for j in range(i+1):part=part.cut(cyl(.75,-1,8,x-3*j,-13))
    return valid(part)
def make_files(path):
    path.mkdir()
    def out(k,ext):
        return path/f'{k}_{stamp}.{ext}'
    info={'mesh':{},'model':{}}
    def export(k,s):
        f=out(k,'stl')
        s.exportStl(str(f),tolerance=.006,angularTolerance=.033,relative=False)
        info['mesh'][k]=mesh_report(f,s.Volume())
        print('verified',k,flush=True)
    export('bearing_coupon',coupons())
    for b in fixtures:
        k=str(b.case)
        p=b.parts()
        export('rotor_'+k,p['rotor'].translate((0,0,-b.gap)))
        export('deck_'+k,p['deck'].translate((0,0,3)))
        if b.case==2566:
            export('stand_print_two',b.leg().rotate((0,0,0),(0,1,0),-90).translate((0,0,7)))
            export('catch',upright(p['tray']))
        blank='blank_'+k+'_print_two'
        info['mesh'][blank]=stl_blank(b,out(blank,'stl'))
        check=b.checks(p)
        check['initial_signed_horizontal_fit_mm']={v:load_checks(b,v) for v in ('solo','edge','rider')}
        assembly=cq.Compound.makeCompound([upright(s) for s in p.values()])
        file=out('assembly_'+k,'step')
        cq.exporters.export(assembly,str(file))
        back=cq.importers.importStep(str(file)).val()
        vs=lambda s:sorted(x.Volume() for x in s.Solids())
        assert back.isValid() and len(back.Solids())==len(p) and np.allclose(vs(back),vs(assembly),rtol=2.e-6,atol=1.e-4)
        check['STEP_solids_reimported']=len(back.Solids())
        check['max_reimport_volume_delta_mm3']=max(abs(np.array(vs(back))-vs(assembly)))
        check['station_extents_mm']=list(np.ptp(bounds(assembly),axis=0))
        info['model'][k]=check
    with out('verification','json').open('x') as f:json.dump(info,f,indent=2)
if __name__=='__main__':
    from datetime import datetime
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    make_files(here/('parts_'+stamp))

