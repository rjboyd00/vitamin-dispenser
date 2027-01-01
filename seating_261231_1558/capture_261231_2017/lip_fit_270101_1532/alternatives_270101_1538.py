"""Cross-check alternative closure geometries and intersect independent polygons against analytic contact limits."""
from handoff_270101_1534 import *
from projection_270101_1538 import Polygon
def main():
    limits=list(csv.DictReader((D/'roll_limits_270101_1537.csv').open()))
    _,readings=panel()
    dx,dz=np.array([[float(z['dx']),float(z['dz'])]for z in readings]).T
    alts=[('sweepV75',3.3,0.,2.2,1.8),('gap24',2.4,0.,2.2,1.8),('gap27',2.7,0.,2.2,1.8),
      ('gap22',2.2,0.,2.2,1.8),('flare24',2.4,0.,2.2,2.1),('steep24',2.4,0.,1.05,1.8),
      ('biased24',2.4,.65,2.2,1.8),('biasedL24',2.4,-.65,2.2,1.8)]
    geometries={}
    checks=[]
    for rec in limits:
        i=int(rec['case']);a=int(rec['angle'])
        sec=Section(i,a,0.)
        z=float(rec['center'])
        geometries[i,a]=Polygon(sec.q+[0.,z])
    for name,gap,ofs,run,w in alts:
        jaws=[Polygon([(side*x+ofs,z)for x,z in [(gap/2,22.85),(gap/2,23.3),(gap/2+run,24.85),(30,24.85),(30,22.85)]])for side in [-1,1]]
        m=np.hypot(np.maximum(0,gap/2-np.abs(dx-ofs)),np.maximum(0,.2-dz))-.15
        min_side=min(np.min(np.maximum(0,.5-dz)-.15),np.min(m))
        # Check only X in support. Endpoint elevations and slope changes yield the maximum.
        x=np.array([*[-w,w],*[ofs+d*t for d in (-1,1) for t in (gap/2,gap/2+run)]])
        x=x[np.abs(x-ofs)>=gap/2-1.e-7]
        ramp=24+17.04/(16.-w)*np.maximum(0.,np.abs(x)-w)
        peak=max(23.30+1.55*np.minimum(1.,(abs(x-ofs)-gap/2)/run)-ramp)
        for angle in [0,20,30,45,60,75,90]:
            count=[0,0,0]
            for rec in [z for z in limits if int(z['angle'])==angle]:
                poly=geometries[int(rec['case']),angle]
                flags=[poly.intersection(j).area>1.e-11 for j in jaws]
                if run==2.2:
                    ll=float(rec['limit_left']);rr=float(rec['limit_right'])
                    test=[ll>gap/2-ofs+5.e-7,rr>gap/2+ofs+5.e-7]
                    assert flags==test,(name,rec,flags,test)
                count[sum(flags)]+=1
            checks.append(dict(arm=name,gap=gap,offset=ofs,angle=angle,neither=count[0],one=count[1],both=count[2],
                beam_margin=min_side,beam_clips=sum(m<0),worst_corner=peak,projected_to_jaw=peak+.24))
    table('options',checks)
if __name__=='__main__':main()
