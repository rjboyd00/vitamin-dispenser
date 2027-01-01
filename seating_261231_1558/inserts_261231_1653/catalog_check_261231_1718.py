"""Check every chosen single-pocket assignment at the actual stated internal dimensions."""
from axial_261231_1701 import *
import csv,gzip
from pathlib import Path

def assigned(path):
    data=np.load(path)
    b=data['b']
    slide=b.shape[1]==2
    h=data['hits'].astype(bool)
    assert h.shape==(len(b),len(d))and h.any(axis=0).all()
    sel=np.argmin(np.where(h,b.prod(axis=1)[:,None],np.inf),axis=0)
    n,idx=np.unique(sel,return_inverse=True)
    b=b[n];idx=idx.ravel()
    nominal=b[idx]
    if slide:nominal=np.column_stack([axial,nominal])
    # Use whole micrometres in the catalog and repeat the proof after rounding upward.
    box=np.ceil(nominal*1000-1e-9)/1000
    assert np.min(box-d)>=.5
    scores=check(e,box,40000,27)
    which=scores<=0
    for i in np.flatnonzero(which):
        scores[i]=hullcheck(i,box[i],200000,29)[0]
    if not (scores>0).all():raise ValueError(np.flatnonzero(scores<=0))
    label='S' if slide else 'F'
    ids=[f'{label}{j+1:02}'for j in idx]
    print(path,len(n),'unique;',sum(which),'hull;',np.min(box-d,axis=0),'tightest clearance;',box.max(0),'upper dimensions')
    return ids,box,which

def write(files):
    families=[assigned(f) for f in files]
    assert [x[0][0][0] for x in families]==['F','S']
    stamp0=stamp()
    with gzip.open(ROOT/'depth/settings_261231_1704.csv.gz','rt') as stream:
        depth=list(csv.DictReader(stream))
    assert len(depth)==len(d)
    ids=[[]for _ in lib.rows]
    for q in lib.cases:ids[q['id']].append(q['case_id'])
    path=ROOT/('pocket_assignments_'+stamp0+'.csv.gz')
    dims=['length','width','depth']
    with gzip.open(path,'xt',newline='') as f:
        writer=csv.writer(f)
        header=['row_id','mesh_id','case_ids','shape','pill_axes_in_box_order','pill_long_mm','pill_mid_mm','pill_short_mm']
        for fam in ['fixed','stop','d5','d6','d7']:
            header.extend([fam+'_key',*[fam+'_'+a+'_mm'for a in dims],fam+'_test'])
        writer.writerow(header)
        for i,p in enumerate(lib.rows):
            a=depth[i]
            assert i==int(a['row_id']) and p['shape']==a['shape']
            r=[i,p['mesh_id'],'|'.join(map(str,ids[i])),p['shape'],a['pill_axes_in_box_order'],*[f'{x:.7f}'for x in d[i]]]
            for keys,box,which in families:
                r.extend([keys[i],*[f'{x:.3f}' for x in box[i]],'surface' if which[i]else 'ellipsoid'])
            for n in (5,6,7):
                vals=[a[f'{q}_mm_{n}']for q in 'LWH']
                r.extend([f'D{n}-{vals[2]}',*vals,a[f'test_{n}']])
            writer.writerow(r)
    with gzip.open(path,'rt') as f:
        saved=list(csv.DictReader(f))
    assert len(saved)==len(d) and sum(len(x['case_ids'].split('|')) for x in saved)==len(lib.cases)
    dest=ROOT/('pocket_sizes_'+stamp0+'.csv')
    with dest.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['family','key','length_mm','width_mm','depth_mm','assigned_meshes','candidate_file'])
        for j,fam in enumerate(['fixed','stop','d5','d6','d7']):
            groups=Counter(r[fam+'_key']for r in saved)
            for k,count in sorted(groups.items()):
                rows=[r for r in saved if r[fam+'_key']==k]
                spans=[]
                for ix,dim in enumerate(dims):
                    values={r[f'{fam}_{dim}_mm'] for r in rows}
                    variable=(j>0 and ix==0)or(j>1 and ix==1)
                    if not variable:assert len(values)==1
                    spans.append('adjust' if variable else next(iter(values)))
                w.writerow([fam,k,*spans,count,Path(files[j]).name if j<2 else 'depth/settings_261231_1704.csv.gz'])
        print(path.name,dest.name)
    for i in (2074,3661,473,12519):
        r=saved[i];print(i,lib.rows[i]['label'],[r[k]for k in ('fixed_key','stop_key','d7_length_mm','d7_width_mm','d7_depth_mm')])
if __name__=='__main__':
    if not __debug__:raise SystemExit('Please enable assertions')
    write(sys.argv[1:3])
