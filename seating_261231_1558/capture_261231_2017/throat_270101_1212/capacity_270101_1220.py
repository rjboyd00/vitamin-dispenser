"""Sufficient condition excluding a second complete rigid body at arbitrary orientation."""
from pathlib import Path
import sys,csv,math
home=Path(__file__).resolve().parent
audit=home.parent/'span_test_270101_1212'
sys.path.insert(0,str(audit))
from fit_270101_1212 import Catalog,np,limits,part
from scipy.spatial import ConvexHull

def walls():
    limits()
    for j in [124,128]:
        v=part(j)
        y=v[:,1].min()
        section=v[(abs(v[:,1]-y)<1e-5)][:,[0,2]]
        x,z=abs(section[:,0]),section[:,1]
        assert (x.max()>11.80 and x.min()>=4.7999 and z.max()>21.239)
        p=x[z.argmax()]
        assert p<5.74 and math.hypot(p,z.max())>21.9999
        assert (p-4.8)/(z.max()-18.561)<.350
    # For r >= 1.30 all relevant sphere centres are inside the flat part of the plug.
    assert 5.74-1.30<4.58 and -12.375+1.30>-12.20 and 22-1.30<21.28
    assert (14.40-12.95-1.30)<1.30

def bound(v,row):
    eq=ConvexHull(v).equations
    normals=eq[:,:3]
    assert np.max(abs(np.linalg.norm(normals,axis=1)-1))<1e-8
    p=-eq[:,3]-.0001
    b=math.floor(p.min()*1000)/1000.
    height=22-float(row['floor'])
    span=float(row['span'])
    if b<1.30 or 2*b>height or 2*b>span:return None
    rr=np.arange(130,math.floor(b*100)+1,5)*.01
    horizontal=np.maximum(np.linalg.norm(normals[:,[0,2]],axis=1),1.e-12)
    radius=np.floor(((p[:,None]-rr)/horizontal[:,None]).min(0)*1000)/1000
    tilt=np.maximum(0,height/2-rr)
    projection=np.sqrt(np.maximum(0,radius**2-tilt**2))
    # Upper bound on inner half-width at any sphere centre, including the flare.
    width=2*(4.801+.350*np.maximum(0,22-rr-18.56))
    dx=width-2*(rr+projection)
    dy=span-2*(rr+projection)
    dz=height-2*b
    diam=np.sqrt(np.maximum(dx,0)**2+np.maximum(dy,0)**2+dz**2)
    k=diam.argmin()
    assert np.all(rr[k]+radius[k]*horizontal<=-eq[:,3]-.00009)
    assert np.all(b<=-eq[:,3]-.00009)
    return dict(ball=b,inner=rr[k],disk=radius[k],projection=projection[k],dx=dx[k],dy=dy[k],dz=dz,
                diagonal=diam[k],margin=2*b-diam[k],excluded=int(2*b>diam[k]+.001))

def main():
    walls()
    cat=Catalog(extended=True)
    with (audit/'shelf_270101_1216.csv').open()as f:rows=list(csv.DictReader(f))
    assert len(rows)==len(cat.rows)
    out=[]
    for i,row in enumerate(rows):
        assert int(row['id'])==i
        if row['raised']!='1' or row['shelf_single']!='1':continue
        v=cat.vertices(i).astype(float)
        r=bound(v,row)
        if r is None:continue
        if r['excluded']:
            assert row['shelf_pair']=='0' and min(r['dx'],r['dy'],r['dz'])>=0
        out.append(dict(id=i,shape=row['shape'],volume_excludes=int(row['shelf_single_and_excluded']),
                        accepts_upper=int(float(row['span'])<=20.75),**r))
        if i==2074:
            print(out[-1])
            assert r['excluded']
    print(len(out),'checked',sum(q['excluded']for q in out),'excluded',sum(q['excluded']*(1-q['volume_excludes'])for q in out),'additional')
    if '--save' in sys.argv:
        with (home/'capacity_270101_1220.csv').open('x')as f:
            writer=csv.DictWriter(f,fieldnames=list(out[0]));writer.writeheader();writer.writerows(out)
if __name__=='__main__':main()
