"""Check the local files, closed hulls, source coverage, and independent mass cases."""
from collections import Counter
from pathlib import Path
import csv,hashlib,json
import numpy as np
from catalog_261231_1610 import Catalog,STAMP,HERE,EXT

def read(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def hull_checks(lib):
    seen=set()
    nv=nf=0
    minvol=1e20
    for d in lib.rows:
        i=d['id']
        v=lib.vertices(i)
        f=lib.faces(i).astype(np.int64)
        assert d['first_vertex']==nv and d['first_face']==nf
        nv+=len(v);nf+=len(f)
        assert d['n_vertices']==len(v) and d['n_faces']==len(f)
        assert np.isfinite(v).all() and len(f)>=4 and f.min()>=0 and f.max()<len(v)
        assert d['vertex_sha256']==hashlib.sha256(v.tobytes()).hexdigest()
        cloud=v.copy();cloud[cloud==0]=0
        key=hashlib.sha256(np.unique(cloud,axis=0).tobytes()).digest()
        assert key not in seen,i
        seen.add(key)
        ext=np.array([d[k]for k in ('width_mm','thickness_mm','length_mm')])
        assert np.allclose(np.min(v,axis=0),-ext/2,rtol=0,atol=3e-6)
        assert np.allclose(np.max(v,axis=0),ext/2,rtol=0,atol=3e-6)
        # Closed, oriented surfaces. Every directed edge occurs with its reverse.
        edges=(f*len(v)+np.roll(f,-1,axis=1)).ravel()
        assert len(np.unique(edges))==len(edges)
        assert np.array_equal(np.sort(edges),np.sort(edges%len(v)*len(v)+edges//len(v)))
        a,b,c=v.astype(float)[f].transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        volume=np.sum(normal*a,axis=1)/6
        assert np.min(volume)>0,(i,min(volume),d['shape'])
        assert np.isclose(volume.sum(),d['volume_mm3'],rtol=1e-5,atol=1e-5),(i,volume.sum(),d['volume_mm3'])
        # Original faces were generated before float32 storage. Check each supporting plane.
        unit=normal/np.linalg.norm(normal,axis=1)[:,None]
        violation=np.max(unit @ v.astype(float).T-np.sum(unit*a,axis=1)[:,None])
        assert violation<2e-4,(i,violation,d['shape'])
        minvol=min(minvol,volume.sum())
    print(f'{len(seen)} distinct, closed, outward convex hulls, {nv} vertices, {nf} faces. Smallest volume {minvol:.4f} mm3.')

def cross_checks(lib):
    source=read(HERE/f'crosswalk_{STAMP}.csv')
    aliases=read(HERE/f'aliases_{STAMP}.csv')
    assert len(source)==len(aliases)==24478
    for i,d in enumerate(aliases):
        assert int(d['crosswalk_line'])==i+2
        for k in ['id','code','label','origin','mesh_id','mass_g','mass_proxy']:assert d[k]==source[i][k]
    aliases+=read(HERE/f'escapement_cases_{EXT}.csv')
    ids=set()
    for a in aliases:
        q=lib.cases[int(a['case_id'])]
        assert q['id']==int(a['id']) and abs(q['mass_g']-float(a['mass_g']))<1e-8
        ids.add(q['case_id'])
    assert ids==set(range(len(lib.cases)))
    assert len(set((q['id'],round(q['mass_g'],8)) for q in lib.cases))==len(lib.cases)
    assert len(set((q['id'],round(q['mass_g'],8))for q in lib.cases if q['tilt']))==250
    registry={int(q['mesh_id']):int(q['id']) for q in aliases if q['origin']=='Korean registry'}
    assert set(registry)==set(range(12505)) and len(set(registry.values()))==12502
    assert len(set(q['code'] for q in aliases if q['origin']=='Korean registry'))==24091
    print('All case IDs and masses resolved. Alias counts by source',Counter(q['origin'] for q in aliases))
    return registry

def archive_checks(lib,registry):
    from build_catalog_261231_1613 import ROOT, H, configs, dims
    with np.load(H/'meshes_261229_2339.npz') as z:
        v,f=z['vertices'],z['faces']
    for r in read(H/'hulls_261229_2339.csv'):
        i=registry[int(r['mesh_id'])]
        a,b=int(r['first_vertex']),int(r['first_face'])
        assert np.array_equal(lib.vertices(i),v[a:a+int(r['n_vertices'])])
        assert np.array_equal(lib.faces(i),f[b:b+int(r['n_faces'])])
    def key(s,l,w,h,m):
        return ('oval' if s=='round' else s,*(round(float(a),7)for a in (l,w,h,m)))
    canonical={key(c['shape'],c['length_mm'],c['width_mm'],c['thickness_mm'],c['mass_g']) for c in lib.cases}
    paths=0
    for folder in ['drum_trials','axial_study','shape_study','product_study','tilt_study','orient_study','bridge_study','handoff_study']:
        checked=set()
        for path in sorted(ROOT.glob(folder+'_*/results/*/config*.json')):
            paths+=1
            for c in configs(json.loads(path.read_text())):
                k=key(*dims(c),c['mass'])
                assert k in canonical,(folder,k)
                checked.add(k)
        assert checked
        print(folder,len(checked),'distinct dimension/mass tuples')
    print(paths,'archived configurations scanned. All 12,505 mesh IDs reproduce their source buffers exactly.')

if __name__=='__main__':
    import sys
    catalog=Catalog(extended=True)
    registry=cross_checks(catalog)
    if '--archives' in sys.argv:archive_checks(catalog,registry)
    hull_checks(catalog)

