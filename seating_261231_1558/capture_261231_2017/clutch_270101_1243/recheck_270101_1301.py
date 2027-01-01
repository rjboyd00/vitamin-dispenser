"""Cross-check exact dimensions, without rounding the nominal spans from the CAD rules."""
from effects_270101_1259 import *
from math import sqrt
def exact(row):
    i=int(row['case'])
    fam=lib.rows[int(row['family'])]
    src=lib.rows[i]
    length,width,depth=[(fam if val=='1' else src)[k] for val,k in zip(row['setting'][1:],('length_mm','width_mm','thickness_mm'))]
    l=length+1.2
    f=sqrt(21.8**2-4.58**2)-depth-.55
    w=width+1.05 if width/2+.525<=3.68 else 9.6
    assert abs(l-float(row['length']))<.000051 and abs(w-float(row['width']))<.000501 and abs(f-float(row['floor']))<.000006
    v=lib.vertices(i).astype(float)
    x=v[:,0]-(v[:,0].min()+v[:,0].max())/2
    z=v[:,1]-v[:,1].min()+f
    gap=min((l-raw[i,0]-.10)/2,(w-raw[i,1]-.10)/2,21.90-np.hypot(x,z).max())
    box=np.array([l+.10,w+.10,22.1-f])
    if gap<.25-1.e-10:test='no_flat'
    elif check(e[i],np.sort(box)[::-1],40000,29)>0:test='ellipsoid'
    elif hullcheck(i,box,200000,29)[0]>0:test='hull'
    else:test='unknown'
    return dict(setting=row['setting'],case=i,family=row['family'],clearance_mm=round(gap,7),test=test)
def verify():
    with (D/'fit_cases_270101_1259.csv').open() as f:rows=[exact(r)for r in csv.DictReader(f)]
    assert len(rows)==288
    for key,v in by(rows,'setting').items():print(key,Counter(r['test']for r in v),min(r['clearance_mm']for r in v))
    save('exact',rows)
def transfer():
    rows=read('holdout',1296)
    first=read('shared',864)
    assert not by(rows,'case').keys()&by(first,'case').keys()
    assert not by(rows,'seed').keys()&by(first,'seed').keys()
    print(len(by(rows,'shape')),Counter(r['shape'] for r in rows))
    tables=[];effects=[]
    for label,subset in [('all',rows)]+[(k[0],g) for k,g in by(rows,'insert').items()]:
        d=by(subset,'option')
        for (arm,),g in d.items():
            tbl=totals(g)
            print(label,arm,tbl['n'],tbl['counted_one'],tbl['intact_check'],tbl['mult'],tbl['pinch_flag'])
            tables.append(dict(family=label,arm=arm,**tbl))
        for a,b in [('custom','shared'),('shorten','shared'),('custom','shorten')]:
            effects.extend(paired(d[a,],d[b,],label+' '+a+' to '+b))
    save('transfer',tables);save('replication',effects)

def save(stem,rows):
    with (D/(stem+'_270101_1301.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

if __name__=='__main__':
    if sys.argv[-1]=='verify':verify()
    else:transfer()
