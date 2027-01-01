"""Read the two hard failures, test solid pair placements, and bracket single occupancy."""
from envelope_270101_1506 import D, F, lib, certificate, hullcheck, core
from scipy.spatial import ConvexHull
import json, csv, gzip
from collections import Counter
from datetime import datetime
import numpy as np
STAMP=datetime.now().strftime('%y%m%d_%H%M')
G=D.parent/'gentle_270101_1444'
C=D.parent/'clutch_270101_1243'
FAIL=(1984,8178)
r=1.25
L,W=15.48,6.77
RUN=(('nominal',0.,0.),('span10',.1,0.),('span10_ecc295',.1,.295))

def table(stem,rows):
    with (D/f'{stem}_{STAMP}.csv').open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(stem,len(rows))

def read(path):
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f))

def geometry():
    # The compiled cross section is in mm. ID145 is a cylinder, not its recorded AABB.
    objects=json.loads((D.parent/'wear_gap_270101_1447'/'center_270101_1448.json').read_text())
    points=[np.array(o['points']) for o in objects]
    assert objects[145]['kind']==5 and objects[145]['move']=='drum'
    for j,lo,hi in [(145,[-22,-14.8,-22],[22,-12.375,22]),(150,[-4.58,3.105,12.95],[4.58,12.375,21.8]),
        (151,[-4.58,-12.2,12.95],[4.58,3.105,F]),(152,[-4.58,-12.2,F],[-3.385,3.105,21.28]),
        (153,[3.385,-12.2,F],[4.58,3.105,21.28])]:
        assert np.allclose([points[j].min(0),points[j].max(0)],[lo,hi],atol=1e-5,rtol=0)
    out=[]
    for j,a in enumerate(points):
        if a[:,1].max()<-11.3 or a[:,1].min()>2.2 or objects[j]['move']=='drum':continue
        assert objects[j]['move'] in ('fixed','gl','gr')
        v=np.unique(a[:,[0,2]],axis=0)
        if objects[j]['move']!='fixed':
            # Sliding forks move in X alone, bounded below by their Z minima.
            low=a[:,2].min()
        else:
            poly=ConvexHull(v)
            assert np.any(poly.equations[:,-1]>0)
            p=v[poly.vertices]
            d=np.roll(p,-1,axis=0)-p
            t=np.clip(-(p*d).sum(1)/(d*d).sum(1),0.,1.)
            low=np.linalg.norm(p+t[:,None]*d,axis=1).min()
        top=''
        if 28<=j<=48 or 54<=j<=74:
            top=np.sort(np.linalg.norm(v,axis=1))[1]
            assert top<22.5001 and low>22.4566 and a[:,1].min()<=-15.19 and a[:,1].max()>=15.19
        out.append(dict(id=j,motion=objects[j]['move'],lower_bound_R=low,cover_outer_R=top))
    table('guard',out)
    assert min(z['lower_bound_R'] for z in out)>22.4566
    return min(z['lower_bound_R'] for z in out)

def witness(i,bound,vertices):
    x,t,y=lib.vertices(i).astype(float).T
    y=y-y.mean()+(-12.2+3.105)/2
    result=[]
    for placement in ('standing','stacked'):
        if placement=='standing':
            # X'=T, Y'=L, Z'=W is a proper cyclic permutation.
            a=np.c_[t-np.max(t)-.02,y,F+.02+x-x.min()]
            b=np.c_[t-np.min(t)+.02,y,F+.02+x-x.min()]
            gap=np.min(b[:,0])-np.max(a[:,0])
        else:
            # X'=W, Y'=L, Z'=-T is a proper rotation.
            a=np.c_[x,y,F+.02+t.max()-t]
            b=a+[0.,0.,np.ptp(t)+.04]
            gap=np.min(b[:,2])-np.max(a[:,2])
        ab=np.r_[a,b]
        radius=np.hypot(ab[:,0],ab[:,2]).max()
        dx=W/2-np.abs(ab[:,0]).max()
        dy=min(ab[:,1].min()+12.2,3.105-ab[:,1].max())
        dz=ab[:,2].min()-F
        assert min(gap,dx,dy,dz)>0 and ab[:,1].min()>-11.3 and ab[:,1].max()<2.2
        ok=radius<bound
        if ok:vertices[f'case{i}_{placement}']=np.stack([a,b])
        result.append(dict(case=i,placement=placement,pair_gap=gap,side_gap=dx,axial_gap=dy,
            floor_gap=dz,peak_z=ab[:,2].max(),peak_radius=radius,cover_gap=bound-radius,
            outcome='clear_for_full_sweep' if ok else 'fails_this_placement'))
    return result

def test_geometry(i,profiles):
    x,t,y=lib.vertices(i).astype(float).T
    t-=t.min()
    # Cross-check every eroded-core support ball against independent original convex-hull planes.
    k,n=core(i,r)
    v=lib.vertices(i).astype(float)[:,[2,0,1]]
    v-=(v.min(0)+v.max(0))/2
    h=ConvexHull(v)
    assert np.max(k@h.equations[:,:3].T+h.equations[:,3]+r)<-1e-8
    records=[]
    for label,tol,run in RUN:
        flat_top=np.min(np.sqrt((21.75-tol-run)**2-x*x)-t)
        for mouth in sorted(set(v[2] for v in profiles)):
            floors=sorted(set(f for f,toe,w in profiles if w==mouth))
            ans=certificate(i,floors,r,tol,run,width=mouth)
            for (floor, toe, width) in profiles:
                if width!=mouth:continue
                nd=int(ans[floors.index(floor)])
                # Upper extension is conservatively clipped at rim width.
                span=toe+(mouth/2-toe)*np.clip(t/(21.28-floor),0,1)
                slack=2*np.min(span-np.abs(x))-tol
                length=L-np.ptp(y)-tol
                fit=bool(slack>=.5-1e-6 and length>=.5-1e-6 and floor<=flat_top)
                records.append(dict(case=i,shape=lib.rows[i]['shape'],budget=label,floor=floor,
                    toe=toe,width=width,rotation_nodes=nd,excluded=nd>0,
                    axial_slack=length,lateral_slack=slack,max_flat_shelf=flat_top,flat_fit=fit,
                    both=fit and nd>0))
    return records

def main():
    print('stamp',STAMP,flush=True)
    archive=read(C/'sharing_270101_1255.csv.gz')
    cases=read(G/'resized_270101_1444.csv.gz')+read(G/'pilot_270101_1446.csv.gz')
    bad=[z for z in cases if int(z['lower'])>=2]
    assert len(bad)==7 and len({z['pose'] for z in bad})==4
    assert set(int(z['case']) for z in bad)==set(FAIL)
    assert all(z['insert']=='7962' and z['toe']=='3.385' and abs(float(z['floor'])-F)<1e-5 for z in bad)
    replay=read(D.parent/'double_stop_270101_1503'/'replay_270101_1504.csv.gz')
    paired=[]
    for row in bad:
        b,=[z for z in replay if z['arm']=='base' and all(z[t]==row[t] for t in ('case','pose','face','seed','lower','lower_ids'))]
        paired.append({t:b[t] for t in ('case','pose','face','seed','lower','lower_ids','packing','max_radius','low_relative')})
    table('replays',paired)
    bound=geometry()
    vertices={};records=[];old=[]
    for i in FAIL:
        records.extend(witness(i,bound,vertices))
        for a in (0.,.1,.25):
            code=archive[i]['7962_'+str(round(a*100))]
            assert int(archive[i]['row'])==i
            ans=hullcheck(i,[[L+a,W+a,R-F+a] for R in (22,22.5001)],18000,27)
            if a<=.1:assert code=='hull' and ans[0]>0 and ans[1]<0
            old.append(dict(case=i,allowance=a,archive_7962=code,old_box_nodes=ans[0],cover_box_nodes=ans[1]))
    table('legacy',old)
    table('pairs',records)
    assert len(vertices)==3
    with (D/f'placements_{STAMP}.npz').open('xb') as f:np.savez_compressed(f,**vertices)
    table('levels',[z for i in FAIL for z in test_geometry(i,[(f,toe,2*toe) for f in [F,*[a/100 for a in range(1650,1821,5)]] for toe in (3.385,3.66)])])
    ids=sorted({int(z['case']) for z in cases if z['insert']=='7962'})
    profiles=[(f,3.385,W) for f in (F,17.,17.3,17.7,18.2)]+[(f,toe,7.32) for f in (17.3,17.7) for toe in (3.1,3.25)]
    panel=[z for i in ids for z in test_geometry(i,profiles)]
    table('panel',panel)
    summary=[]
    for label,_,_ in RUN:
        for f,toe,w in profiles:
            group=[z for z in panel if z['budget']==label and z['floor']==f and z['toe']==toe and z['width']==w]
            assert len(group)==len(ids)
            focus=[z for z in group if z['case'] in FAIL]
            summary.append(dict(budget=label,floor=f,toe=toe,width=w,models=len(ids),
                flat_fit=sum(z['flat_fit'] for z in group),both=sum(z['both'] for z in group),
                focus_excluded=sum(z['excluded'] for z in focus),focus_both=sum(z['both'] for z in focus)))
    table('summary',summary)
if __name__=='__main__':main()
