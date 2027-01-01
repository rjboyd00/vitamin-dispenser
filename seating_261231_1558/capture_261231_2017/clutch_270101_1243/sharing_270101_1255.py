"""Refine three physical insert envelopes and two custom families using inner hulls."""
from pathlib import Path
import sys, csv, gzip, numpy as np, time
from collections import Counter
D=Path(__file__).resolve().parent
I=D.parents[1]/'inserts_261231_1653'
sys.path.insert(0,str(I))
from polish_261231_1659 import lib, raw, hullcheck, check, e
from multiprocessing import get_context
N=len(lib.rows)
def refine(job):
    i,g=job
    return i,hullcheck(i,g,18000,27)>0
def run():
    rows=list(csv.DictReader(gzip.open(D/'containment_270101_1248.csv.gz','rt')))[:N]
    assert all(int(r['row'])==i for i,r in enumerate(rows))and N==12684
    v=lib._v.astype(float)
    off=lib.offsets[:-1]
    lo=np.minimum.reduceat(v,off)
    centers=lo+raw[:,[1,2,0]]*[.5,0,.5]
    assert np.allclose(raw[:,[1,2,0]],np.maximum.reduceat(v,off)-lo)
    v-=np.repeat(centers,np.diff(lib.offsets),axis=0)
    labels=[];codes=[];boxes=[]
    fam=np.array([[float(r['combined_length']),float(r['combined_width']),float(r['combined_floor'])]for r in rows])
    for tol in (0,.10,.25):
        for i in [2074,9013,7962]:
            name=f'{i}_{int(tol*100)}'
            length,width,_=fam[i]
            floor=np.sqrt(21.8**2-4.58**2)-lib.rows[i]['thickness_mm']-.55
            maxfloor=np.minimum.reduceat(np.sqrt((21.75-tol)**2-v[:,0]**2)-v[:,1],off)
            fit=(raw[:,0]+.50+tol<=length+1e-9)&(raw[:,1]+.50+tol<=width+1e-9)&(maxfloor>=floor)
            box=np.tile([length+tol,width+tol,22-floor+tol],(N,1))
            pair=np.array([r[str(i)+'_pair']!=''for r in rows])
            status=np.where(~fit,'no_flat',np.where(pair,'pair','unknown'))
            if tol==0:assert np.array_equal(fit,[r[str(i)]!='no_flat'for r in rows])
            labels.append(name);codes.append(status);boxes.append(box)
    for label in ('combined','crown'):
        labels.append(label)
        codes.append(np.array([r[label]if r[label]!='unresolved'else 'unknown'for r in rows]))
        dims=np.array([[float(r[label+'_'+k])for k in ('length','width','floor')]for r in rows])
        dims[:,2]=22-dims[:,2]
        boxes.append(dims+.00001)
    boxes=np.array(boxes)
    codes=np.array(codes,dtype='U12')
    # Re-run the ellipsoid test with a small positive numerical allowance for exported spans.
    for j in range(len(labels)):
        ix=np.flatnonzero(np.isin(codes[j],['unknown','excluded']))
        ok=check(e[ix],np.sort(boxes[j,ix],axis=1)[:,::-1],18000,26)>0
        codes[j,ix]=np.where(ok,'ellipsoid','unknown')
    ix=np.flatnonzero((codes=='unknown').any(0))
    print('Hull checks',len(ix),sum((codes=='unknown').sum(1)),flush=True)
    with get_context('spawn').Pool(3)as pool:
        for k,(i,ok)in enumerate(pool.imap_unordered(refine,[(i,boxes[codes[:,i]=='unknown',i])for i in ix],chunksize=9)):
            js=np.flatnonzero(codes[:,i]=='unknown')
            codes[js[ok],i]='hull'
            if k%500==0:print(k,flush=True)
    proven=np.isin(codes,['ellipsoid','hull'])
    agg=[]
    for j,label in enumerate(labels):
        print(label,Counter(codes[j]),int(proven[j].sum()))
        agg.append(dict(insert=label,count=N,excluded=int(proven[j].sum()),**{k:int(sum(codes[j]==k))for k in ('ellipsoid','hull','unknown','pair','mount','no_flat')}))
    for j in range(0,9,3):
        print('union',labels[j],proven[j:j+3].any(0).sum(),codes[j:j+3,[2074,9013,7962]])
        if j:print('unresolved at tighter tolerance despite a wider-box pass',int(np.sum(proven[j:j+3]>proven[j-3:j])))
    with (D/'families_270101_1255.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(agg[0]));w.writeheader();w.writerows(agg)
    with gzip.open(D/'sharing_270101_1255.csv.gz','xt')as f:
        w=csv.writer(f);w.writerow(['row','shape',*labels])
        for i,r in enumerate(rows):w.writerow([i,r['shape'],*codes[:,i]])
if __name__=='__main__':run()
