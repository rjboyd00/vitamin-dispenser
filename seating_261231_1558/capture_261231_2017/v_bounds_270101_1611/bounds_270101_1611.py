"""Static containment and constructive pair witnesses, independent of dynamic results."""
from compare_270101_1605 import lib, group17, Paired, options, ET
from collections import Counter
from pathlib import Path
from itertools import permutations, product
import csv, math, numpy as np
D=Path(__file__).resolve().parent
X=3.385
Y0,Y1=-12.20,3.105
L=Y1-Y0
BASE=17.70
K=.65/(X-1.5)
DRUM,COVER,JAW=22.,22.4566,22.85
G=.25
LIMITS=('drum','cover','slide')
groups=set(group17)
def check_model():
    for opt in options[1:3]:
        s=Paired((12541,'solo',0,62.5,1),opt).s
        def v(j):return np.fromstring(ET.fromstring(s.assets[j]).get('vertex'),sep=' ').reshape(-1,3)
        for j in (105,106):
            a=v(j)
            np.testing.assert_allclose(np.unique(abs(a[:,0])),[1.5,X])
            np.testing.assert_allclose(np.unique(a[:,1]),[Y0,Y1])
            np.testing.assert_allclose(np.unique(a[:,2]),[BASE,BASE+.65])
        for j in (102,103):
            np.testing.assert_allclose(abs(v(j)[:,0]).min(),X)
        np.testing.assert_allclose(v(82)[:,1].min(),Y1)
        for j in (78,79):np.testing.assert_allclose(v(j)[:,2].min(),JAW)
def shape(i):
    r=lib.cases[i]
    assert i==r['case_id']
    a=lib.vertices(r['id']).astype(float)
    a-=.5*(a.min(0)+a.max(0))
    np.testing.assert_allclose(np.ptp(a,axis=0),[r[k+'_mm'] for k in ('width','thickness','length')],atol=5e-6,rtol=0.)
    return a
def clearance(side,end,rad,z):
    return np.minimum(min(side,end),[DRUM-rad,COVER-rad,JAW-z])
def seat(x,z,dx=0.,dz=0.):
    xx=x+dx
    rise=np.maximum(0.,np.abs(xx)-1.5)*K
    room=BASE+max(rise-z)+dz
    top=room+z
    return max(np.hypot(xx,top)),max(top),room
def box(width,length,thick,axis,gap):
    dims=[width,length,thick]
    dims[axis]=2*dims[axis]+gap
    w,l,t=dims
    h=BASE+max(0.,w/2-1.5)*K+t
    return clearance(X-w/2,(L-l)/2,math.hypot(w/2,h),h)
def vertex_pairs(x,t,w,l,h):
    """Flat shapes and independent broad-face flips. Pair separation uses a separating plane."""
    out=[]
    def test(kind,sa,sb,dx,dy,stack):
        p=seat(x,sa*t,-dx)
        q=seat(x,sb*t,dx) if not stack else (max(np.hypot(x,p[1]+G+sb*t+h/2)),p[1]+G+h,p[1]+G+h/2)
        c=clearance(X-dx-w/2,(L-l)/2-dy,max(p[0],q[0]),max(p[1],q[1]))
        if max(c)>=G:
            out.append((kind,sa,sb,dx,dy,p[2],q[2],*c))
    for sa,sb in product((-1,1),repeat=2):
        if 2*l+3*G<=L:test('end',sa,sb,0.,(l+G)/2,False)
        if 2*w+3*G<=2*X:test('side',sa,sb,(w+G)/2,0.,False)
        if 2*h+2*G<=JAW-BASE:test('stack',sa,sb,0.,0.,True)
    return out
def make(i):
    r=lib.cases[i]; a=shape(i)
    x,t,y=a.T;w,h,l=np.ptp(a,axis=0)
    side=X-w/2;end=(L-l)/2
    data=dict(case_id=i,geometry_id=r['id'],shape=r['shape'],in89=int(i in groups),synthetic=int(i>=12717),
              width_mm=w,length_mm=l,thickness_mm=h,side_gap=side,end_gap=end)
    fits=[]
    for label,z in [('up',t),('down',-t)]:
        rad,top,center=seat(x,z)
        c=clearance(side,end,rad,top)
        data.update({label+'_lift':center-h/2-BASE,label+'_R':rad,label+'_top':top})
        fits.append(c)
    for lim,gap in zip(LIMITS,np.minimum(*fits)):
        data[lim+'_both_gap']=gap
        data[lim+'_both']=int(gap>=G)
    if min(side,end)<0.:
        pair=[]
    else:pair=vertex_pairs(x,t,w,l,h)
    for j,lim in enumerate(LIMITS):
        data[lim+'_pair']='|'.join(sorted({u[0] for u in pair if u[7+j]>=G}))
    types=[]
    if min(w,h,l)<=JAW-BASE-G and max(w,h,l)<=L-2*G:
        for order in permutations(range(3)):
            ww,ll,tt=([w,l,h][j]for j in order)
            if ww+2*G>2*X or tt+G>JAW-BASE:continue
            for idx,name in enumerate(['side','end','stack']):
                c=box(ww,ll,tt,idx,G)
                if max(c)>=G:types.append((''.join('wlt'[j]for j in order),name,*c))
    for j,lim in enumerate(LIMITS):
        data[lim+'_box']='|'.join(code+'-'+kind for code,kind,*g in types if g[j]>=G)
    witness=[]
    for kind,sa,sb,dx,dy,za,zb,*gaps in pair:
        witness.append(dict(case_id=i,method=kind,sign_a=sa,sign_b=sb,dx=dx,dy=dy,z_a=za,z_b=zb,
                            **dict(zip(LIMITS,gaps))))
    return data,witness
def write(stem,rows):
    with (D/f'{stem}_270101_1611.csv').open('x',newline='')as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        for r in rows:out.writerow({k:round(float(v),8)if isinstance(v,(float,np.floating))else v for k,v in r.items()})
def main():
    check_model()
    assert len(lib.cases)==12773 and len(groups)==89
    results=[];pairs=[]
    for i in range(len(lib.cases)):
        row,witness=make(i)
        results.append(row);pairs.extend(witness)
    seat_table=D.parent/'double_fit_270101_1503'/'twin_seat_270101_1510.csv'
    with seat_table.open()as f:
        checks=[r for r in csv.DictReader(f)if r['floor']=='17.7'and r['budget']=='span10']
    assert set(int(k['case'])for k in checks)==groups
    for k in checks:
        s=results[int(k['case'])]
        assert abs(DRUM-max(s['up_R'],s['down_R'])-float(k['radial_to_22']))<1e-6
    write('bounds',results);write('placements',pairs)
    for tag,rows in [('all',results),('89',[r for r in results if r['in89']]),('odd',[r for r in results if r['synthetic']])]:
        for limit in LIMITS:
            print(tag,limit,len(rows),'one,both faces',sum(r[limit+'_both']for r in rows),'pair',sum(bool(r[limit+'_pair'])for r in rows),
                'box',sum(bool(r[limit+'_box'])for r in rows),'flatbox',sum('wlt-'in r[limit+'_box']for r in rows),
                'union',sum(bool(r[limit+'_box'] or r[limit+'_pair'])for r in rows))
if __name__=='__main__':main()
