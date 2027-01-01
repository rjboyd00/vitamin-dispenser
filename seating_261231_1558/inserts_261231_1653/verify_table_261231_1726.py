"""Verify every entry in a saved assignments file, without repeating the set search."""
import csv, gzip, sys
from pathlib import Path
from polish_261231_1659 import *
from collections import Counter
def verify(file):
    with gzip.open(file,'rt') as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==len(lib.rows)==len(d)==12684
    assert sorted((int(q),int(r['row_id']))for r in rows for q in r['case_ids'].split('|'))==[(q['case_id'],q['id']) for q in lib.cases]
    for i,row in enumerate(rows):
        assert int(row['row_id'])==i and row['shape']==lib.rows[i]['shape'] and int(row['mesh_id'])==lib.rows[i]['mesh_id']
        spans,n,v=prep(i)
        assert np.array_equal(raw[i],spans)
        assert (np.linalg.norm(n*a[i,3:],axis=1)<1).all()
        assert row['pill_axes_in_box_order']==''.join('LWT'[j]for j in np.argsort(-raw[i],kind='stable'))
        assert np.max(abs(np.array([float(row[f'pill_{k}_mm'])for k in ['long','mid','short']])-d[i]))<1.e-6
    print('Verified every archived span, axis order, inscribed ellipsoid, and case assignment.')
    for family in ('fixed','stop','d5','d6','d7'):
        nominal=np.array([[float(r[f'{family}_{k}_mm']) for k in ('length','width','depth')]for r in rows])
        mask=np.array([r[family+'_test']=='surface' for r in rows])
        tol=np.full_like(nominal,dict(fixed=0.,stop=0.,d5=.040,d6=.075,d7=.10)[family])
        if family=='d5':
            bounds={2.14:.020,3.31:.005,4.95:.025,7.50:.050,11.70:.050}
            tol[:,2]=[bounds[k]for k in nominal[:,2]]
        assert np.all(nominal-tol-d>=.50)
        spans=nominal+tol
        ids={}
        offset=0 if family=='fixed' else 1 if family=='stop' else 2
        for i,r in enumerate(rows):
            key=r[family+'_key']
            value=tuple(nominal[i,offset:])
            assert ids.setdefault(key,value)==value
        assert len(set(ids.values()))==len(ids)
        assert offset!=2 or len(ids)==int(family[-1])
        ok=check(e[~mask],spans[~mask],40000,27)
        assert (ok>0).all()
        for i in np.flatnonzero(mask):
            assert hullcheck(i,spans[i],200000,29)[0]>0,(i,family)
        print(family,len(ids),'sizes covering',len(rows),'rows,',sum(mask),'surface checks. Minimum total gap',round(float((nominal-tol-d).min()),6))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Checks must stay enabled.')
    verify(Path(sys.argv[1]))
