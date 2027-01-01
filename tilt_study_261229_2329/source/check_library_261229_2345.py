"""Check serialized 3D mesh buffers, thickness/width/length, hulls, and drum assignments."""
from palette_261229_2333 import *

def audit():
    folder=ROOT/'bodies_261229_2339'
    with np.load(next(folder.glob('meshes*.npz')),allow_pickle=False) as a:
        v=a['vertices'];f=a['faces']
    def rows(prefix):
        with next(folder.glob(prefix+'*.csv')).open() as q:
            return list(csv.DictReader(q))
    models=rows('hulls')
    ids=rows('map')
    assert len(ids)==len({r['id'] for r in ids})==24091
    assert len(ids)+len(rows('omitted'))==25041
    assert len(models)==len({r['mesh_id'] for r in ids})==12505
    vo=fo=0
    for i,r in enumerate(models):
        assert (i,vo,fo)==tuple(int(r[k]) for k in ['mesh_id','first_vertex','first_face'])
        p=v[vo:vo+int(r['n_vertices'])].astype(float)
        tris=f[fo:fo+int(r['n_faces'])]
        assert len(p)>3 and tris.max()<len(p)
        assert np.allclose(np.ptp(p,axis=0),[float(r[k]) for k in ('W_mm','H_mm','L_mm')])
        a,b,c=p[tris].transpose(1,0,2)
        vol=(np.cross(b-a,c-a)*a).sum(axis=1)/6
        assert min(vol)>0 and np.isclose(vol.sum(),float(r['mm3']),rtol=1e-5,atol=1e-5)
        # The convex exterior has two oppositely directed faces along each edge.
        edges=tris.astype(np.int64)*len(p)+np.roll(tris,-1,axis=1).astype(np.int64)
        flat=edges.ravel()
        assert np.array_equal(np.sort(flat),np.sort(flat%len(p)*len(p)+flat//len(p)))
        vo+=len(p);fo+=len(tris)
    assert vo==len(v) and fo==len(f)
    for r in ids:
        q=models[int(r['mesh_id'])]
        assert [float(q[x]) for x in ['L_mm','W_mm','H_mm']]==[float(r[x]) for x in ['length','width','thickness']]
    dims=geometry(ids)
    core=pick(dims,['R71','U051','A150'])
    kit=np.where(core!='',core,pick(dims,['U028','U061','U071','A114','A138']))
    assert np.all(core==[r['set3'] for r in ids]) and np.all(kit==[r['set8'] for r in ids])
    pair=pick(dims,['U028','U051'])
    assert sum(pair!='')==5261
    print('Passed',len(ids),'products',len(models),'bodies',vo,'vertices',fo,'faces')
if __name__=='__main__':audit()
