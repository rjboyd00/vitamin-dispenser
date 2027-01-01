"""Fixed inventory search. All dimensions and gap values in mm."""
from pathlib import Path
import numpy as np,csv,json,itertools,math
from datetime import datetime
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]

def grid():
    # Four cover gaps for standing forms. Span is the short dimension along the shaft.
    options={}
    for span,gap in [(3.65,4.35),(4.50,5.10),(5.55,6.1),(6.95,7.5)]:
        for depth in (6.6,7.65,8.75,9.65,10.65,11.65,12.65,13.40):
            for width in [depth+.55,depth-1.,depth*.56+.4]:
                if width>=13 or width<span-.6 or depth<span+1:continue
                options['U%03d'%len(options)]=(span,round(width,2),depth,gap)
    for span in (10.3,12.3,14.2,16.2,18.15,19.65,21.0,22.7,24.65,26.3):
        for width in [5.8,6.8,7.65,8.45,9.6,10.95,12.]:
            for depth in (width-.4,width-1.9,width-3.1):
                if depth<3.35 or span<width*1.45 or span>width*3.6:continue
                options['A%03d'%len(options)]=(span,width,round(depth,2),round(span+.6,2))
    options.update(R71=(4.25,8.25,7.65,5.1),R90=(4.65,10.15,9.55,5.10),
                   S08=(3.7,5.2,9.65,4.35),S10=(4.55,6.1,12.1,5.1),
                   GEL=(26.2,9.5,8.98,26.65),VIT=(20.2,9.,6.48,20.65))
    return options
DRUMS=grid()

def registry():
    rows=list(csv.DictReader(next((ROOT/'library').glob('pills_*.csv')).open()))
    keep=[]; seen=set()
    for r in rows:
        if r['flag']!='ok':continue
        l,w,h=[float(r[k]) for k in ('length','width','thickness')]
        if r['id'] in seen:r['flag']='repeat_id'
        elif r['shape'] in ('other','semicircle'):r['flag']='unknown_outline'
        elif h/w>1.3 or l/w>4.5 or w/h>5:r['flag']='extreme_ratio'
        else:
            seen.add(r['id']);keep.append(r)
    return rows,keep

def geometry(rows):
    return np.array([[float(r[k]) for k in ('length','width','thickness')] for r in rows])
def stands(k):return k[0] in 'URS'

def check(dims,key,relax=0):
    span,width,dep,gap=DRUMS[key]
    l,w,h=dims.T
    if stands(key):y,x,z=h,w,l
    else:y,x,z=l,w,h
    # Screen an axis-aligned bounding box within the straight pocket and bore.
    # All three are total slack. The upper limits are empirical design hypotheses.
    dy,dx,dz=span-y,width-x,dep-z
    cap=22-dep+z
    fits=(dy>=.40-relax)&(dx>=.4-relax)&(dz>=.15-relax)&(np.hypot(cap,x/2)<=22.30+relax)
    close=(dy<=np.minimum(3.,y*.60)+relax)&(dx<=np.minimum(2.75,x*.55)+relax)&(dz<=np.minimum(1.75,z*.33)+relax)
    # Screen for two copies in a different principal orientation as well.
    # If their bounding boxes fit, a pair can fit. The converse need not hold.
    possible=fits&close
    idx=np.flatnonzero(possible)
    if len(idx):
        sl,sw,sh=dims[idx].T
        pair=np.zeros(len(idx),bool)
        for v,u,t in itertools.permutations((sl,sw,sh)):
            for j in range(3):
                a=v*(1+(j==0));b=u*(1+(j==1));c=t*(1+(j==2))
                pair|=(a<=span)&(b<=width)&(np.hypot(22-dep+c,b/2)<=22.5)
        possible[idx[pair]]=False
    residual=((dy-1.1)/1.25)**2+((dx-1.05)/1.15)**2+((dz-.55)/.8)**2
    return possible,residual

def fit(dims,keys,relax=0):
    both=[check(dims,k,relax) for k in keys]
    return np.array([t[0] for t in both]).T,np.array([t[1] for t in both]).T
def pick(dims,keys,relax=0):
    m,r=fit(dims,keys,relax)
    i=np.where(m,r,np.inf).argmin(axis=1)
    return np.where(m.any(axis=1),np.array(keys)[i],'')
def inventory():
    from scipy.optimize import milp,LinearConstraint,Bounds
    from scipy.sparse import csc_matrix,hstack,vstack,eye
    rows,valid=registry()
    dims=geometry(valid)
    keys=list(DRUMS)
    flags,_=fit(dims,keys)
    # Exact compression of identical Boolean coverage patterns.
    useful=flags.any(axis=0)
    keys=np.array(keys)[useful]
    M,weights=np.unique(flags[:,useful],axis=0,return_counts=True)
    n,m=M.shape
    print('library',len(rows),len(valid),Counter(r['flag'] for r in rows),'drums',len(DRUMS),m,'patterns',n,flush=True)
    A=hstack([csc_matrix(M.astype(float)),-eye(n)])
    def solve(k):
        constr=LinearConstraint(vstack([A,csc_matrix(np.r_[np.ones(m),np.zeros(n)])]),np.r_[np.zeros(n),k],np.r_[np.full(n,np.inf),k])
        res=milp(c=np.r_[np.zeros(m),-weights],integrality=np.r_[np.ones(m),np.zeros(n)],bounds=Bounds(0,1),
                 constraints=constr,options=dict(time_limit=12.,mip_rel_gap=0))
        take=keys[res.x[:m]>.5].tolist()
        dest=pick(dims,take)
        num=int((dest!='').sum())
        assert len(take)==k and num==round(-res.fun)
        return dict(drums=k,eligible=num,share=round(num/len(valid),6),ids=' '.join(take),
                    upper_bound=math.floor(-res.mip_dual_bound+1e-5),optimal=bool(res.success))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=ROOT/f'coverage_{stamp}';out.mkdir()
    curve=[]
    with (out/f'frontier_{stamp}.csv').open('x') as f:
        for k in [*range(1,31),35,40,50]:
            r=solve(k);curve.append(r)
            if k==1:writer=csv.DictWriter(f,fieldnames=list(r));writer.writeheader()
            writer.writerow(r);f.flush();print(r,flush=True)
    print('all',flags.any(axis=1).sum())
if __name__=='__main__':inventory()
