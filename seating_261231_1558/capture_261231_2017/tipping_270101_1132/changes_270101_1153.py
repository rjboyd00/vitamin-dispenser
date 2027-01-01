"""Rerun identical contacts up to 2.650 s, then change just one command in the 350 ms left to feed."""
from record_270101_1146 import *
import contact_270101_0148 as mon
rec.do_what.argtypes=[ct.c_int];rec.do_what.restype=None
rec.measured.argtypes=[ct.c_void_p];rec.measured.restype=None
mon.drv11=rec
folder=OUT/'change_270101_1153'
folder.mkdir(exist_ok=True)
with gzip.open(next(ROOT.glob('counterfactual_*gz')),'rt')as z:
    original=[r for r in csv.DictReader(z) if r['tag']=='x9013_pile_521']
assert len(original)==8
names=['unchanged','no_roller','no_pad','omit_left','omit_right','slick_floor','slick_walls','slick_both']
job=(9013,'pile',521,62.5,1)
def intervention(j):
    record=np.full((4000,17,7),np.nan)
    rec.record12(record.ctypes.data)
    try:q,rr,tt,stats=mon.investigate(job,j)
    finally:rec.record12(None)
    t=tt[0];r=rr[0];p=record[:len(t)]
    assert np.isfinite(p).all()and np.max(np.abs(t[:,:,9:12]-p[:,12:,:3]))<.001
    ref=next(x for x in original if x['action']==names[j])
    start=int(ref['start']);index=int(ref['leader']);assert start==2650
    assert abs(t[start:,index,5].max()-float(ref['max_tip']))<.00001
    for key in ('drive_ok','confirmed','outcome','through'):assert str(r[key])==ref[key]
    geoms=[]
    for k in range(q.model.ngeom):
        if not q.model.geom_contype[k] and k<q.model.ngeom-q.n:continue
        g=q.model.geom(k);v,f=surface(q.model,k)
        geoms.append(dict(name=g.name or 'part'+str(k),b=int(g.bodyid[0]),group=int(q.groups[k]),v=v,f=f))
    frames=[[k-start,p[k].round(6).tolist()]for k in range(start,len(p),5)]
    meta=dict(action=names[j],through=int(r['through']),confirmed=int(r['confirmed']),outcome=r['outcome'],duration=len(p)-start,tag=r['tag'],file=names[j]+'_270101_1153.mp4')
    with gzip.open(folder/Path(meta['file']).with_suffix('.json.gz'),'xt')as f:json.dump(dict(meta,geoms=geoms,frames=frames),f,separators=(',',':'))
    return meta,hashlib.sha256(p[:start].tobytes()).hexdigest()
if __name__=='__main__':
    with ThreadPoolExecutor(4)as pool:rows=list(pool.map(intervention,range(8)))
    assert len(set(x[1] for x in rows))==1
    (folder/'changes_270101_1153.json').write_text(json.dumps([dict(m,prefix=h) for m,h in rows],indent=2))
    print([(q['action'],q['outcome']) for q,h in rows])

