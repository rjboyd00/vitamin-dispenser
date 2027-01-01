"""Use one model as the resampling unit. Preserve the complete 2 x 2 x 2 treatment grid."""
from summarize_270101_1257 import *
import sys
sys.path.insert(0,str(D.parents[1]/'inserts_261231_1653'))
from polish_261231_1659 import e,check,hullcheck,lib,raw
from itertools import product

def proof(i,r):
    v=lib.vertices(i).astype(float)
    x=v[:,0]-(v[:,0].min()+v[:,0].max())/2
    z=v[:,1]-v[:,1].min()+float(r['floor'])
    l,w,h=(float(r[k]) for k in ('axis_mm','pocket_width','floor'))
    t=.10
    # Export rounds width to .001, floor to .00001, and length to .0001 mm.
    error=np.array([.000051,.000501,.000006])
    box=np.array([l,w,22-h])+error+t
    fits=l-error[0]-t>=raw[i,0]+.5 and w-error[1]-t>=raw[i,1]+.5 and max(x*x+z*z)<=(21.75-t-error[2])**2
    # At z>14.40 the stock chamfer is clear for the entire moving shelf on this panel.
    assert h>15.2
    if not fits:return 'fit unresolved'
    if check(e[i],np.sort(box)[::-1],18000,26)>0:return 'ellipsoid'
    return 'hull' if hullcheck(i,box,18000,27)[0]>0 else 'capacity unresolved'
def analyze(rows):
    t=by(rows,'setting')
    assert len(t)==8
    sites=[];agg=[];effects=[]
    matrix={};names=sorted(k[0]for k in t)
    for label in names:
        subset=t[label,]
        assert len(subset)==432
        stat=totals(subset);n=0
        matrix[label]={}
        for (case,),rs in sorted(by(subset,'case').items()):
            i=int(case)
            assert len(rs)==12 and len(by(rs,'axis_mm','pocket_width','floor'))==1
            item=rs[0];checktype=proof(i,item)
            n+=checktype in ('ellipsoid','hull')
            sites.append(dict(setting=label,case=case,shape=item['shape'],family=item['insert'],
                length=item['axis_mm'],width=item['pocket_width'],floor=item['floor'],tolerance=checktype,**totals(rs)))
            matrix[label][i]=rs
        agg.append(dict(setting=label,statically_screened=n,simulated_here=sum(r['computed']=='True'for r in subset),**stat))
    for (seed,),rs in by(rows,'seed').items():
        assert len(rs)==8 and len(by(rs,'pose','dx','dz','left_bias','right_bias','delay'))==1
        assert all(r['source']in names for r in rs)
        for r in rs:
            o,=[v for v in rs if v['setting']==r['source']]
            assert all(r[k]==o[k] for k in ('prefix','counted_one','success','outcome','axis_mm','pocket_width','floor'))
    for bit,dimension in enumerate(('length','width','floor'),1):
        for k in ('counted_one','intact_check','stall','inhibit','pinch_flag','overlap_flag'):
            delta=[]
            for i in matrix[names[0]]:
                means={label:np.mean([r[k]=='True'for r in matrix[label][i]])for label in names}
                diff=[means[label[:bit]+'1'+label[bit+1:]]-means[label]for label in names if label[bit]=='0']
                delta.append(np.mean(diff))
            rng=np.random.default_rng(805823)
            lo,hi=np.percentile(rng.choice(delta,(30000,len(delta))).mean(1)*100,[2.5,97.5])
            effects.append(dict(shared=dimension,measure=k,models=len(delta),delta_pp=round(np.mean(delta)*100,2),lower_pp=round(lo,2),upper_pp=round(hi,2)))
    diffs=[]
    for a,b in [('000','100'),('011','111'),('000','010'),('000','001'),('111','110')]:
        diffs.extend(paired(t['p'+a,],t['p'+b,],a+' to '+b))
    for name,rs in [('factor_table',agg),('effects',effects),('contrasts',diffs),('fit_cases',sites)]:
        save_here(name,rs)
    print('Actual extra solves',sum(int(r['simulated_here'])for r in agg))

def save_here(name,rs):
    with (D/(name+'_270101_1259.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)

def stability():
    trials=read('fine',128)+read('inertia',128)+read('sensitivity',256)+read('guarded',1104)
    rows=[r for r in trials if r['case']in ('2074','9013','7962','12717') and r['hardware']!='Raised']
    table=[]
    for (hw,us,stress,arm),g in by(rows,'hardware','us','stress','arm').items():
        assert len(g)==64
        for mixed in (False,True):
            z=[r for r in g if (r['load']=='mixed')==mixed]
            table.append(dict(hardware=hw,us=us,stress=stress,arm=arm,mixed=mixed,**totals(z)))
    save_here('stability',table)

if __name__=='__main__':
    if sys.argv[-1]=='stability':stability()
    else:analyze(read('factor',3456))
