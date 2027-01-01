"""Cross-section clearance for level caplets in the 0.65 x 1.885 mm twin-rail floor."""
from audit_270101_1508 import D, FAIL, W, lib, table
import csv
import numpy as np
slope=.65/(3.385-1.5)
def surface(dx):return slope*np.maximum(np.abs(dx)-1.5,0.)
def fit(i,f):
    x,t,y=lib.vertices(i).astype(float).T
    x-=(x.max()+x.min())/2
    def seat(u,v):
        z=v-v.min()
        lift=max(surface(u)-z)
        h=f+z+lift
        return lift,22-max(np.hypot(u,h)),min(np.sqrt(21.355**2-u**2)-h)
    center=np.array([seat(x,z)for z in [t,-t]])
    # Include ±0.25 mm lateral placement with another 0.05 per side allowed for span loss.
    side=np.array([seat(x+d,z) for d in [-.3,.3] for z in [t,-t]])
    return dict(case=i,floor=f,wall_gap=W/2-max(abs(x)),lift=center[:,0].max(),
        radial_to_22=center[:,1].min(),z_margin_21355=center[:,2].min(),z_shifted_21355=side[:,2].min(),
        radial_shifted_to_22=side[:,1].min())
def roll(i,f):
    x,t,_=lib.vertices(i).astype(float).T
    assert np.max(abs([x.max()+x.min(),t.max()+t.min()] if False else np.array([x.max()+x.min(),t.max()+t.min()])))<1e-6
    results=[]
    for angle in np.arange(901)*.1:
        c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        u=c*x-s*t
        v=s*x+c*t
        lo,hi=-W/2-min(u), W/2-max(u)
        assert lo<=hi
        right=max(slope*(u-1.5)-v)
        left=max(slope*(-u-1.5)-v)
        dx=np.clip((left-right)/(2*slope),lo,hi)
        h=max(right+dx*slope,left-dx*slope,-min(v))
        assert abs(max(surface(u+dx)-v)-h)<1e-7
        results.append(dict(case=i,floor=f,tilt_deg=round(angle,1),dx=dx,center_above_floor=h,
                wall_gap=W/2-max(abs(u+dx)),radius=max(np.hypot(u+dx,f+h+v))))
    return results
def main():
    data=[z for z in csv.DictReader((D/'narrow_270101_1509.csv').open())if z['group17']=='True' and z['floor'] in ('17.3','17.7')]
    result=[]
    for z in data:
        stats=fit(int(z['case']),float(z['floor']))
        tol=.35+(.295 if z['budget']=='span10_ecc295' else 0.)
        fit_ok=stats['wall_gap']>=.3 and stats['radial_to_22']>=tol
        translated=stats['wall_gap']>=.3 and stats['radial_shifted_to_22']>=tol
        assert z['nodes']!='' or not fit_ok
        excl=z['status']=='both'
        result.append(dict(**stats,budget=z['budget'],center_fit=fit_ok,
                           center_and_only_one=fit_ok and excl,shift_and_only_one=translated and excl))
    assert len(result)==356
    table('twin_seat',result)
    for budget in ['span10','span10_ecc295']:
        for f in (17.3,17.7):
            subset=[z for z in result if z['budget']==budget and z['floor']==f]
            print(budget,f,'center, both, shifted both',*[sum(z[field]for z in subset) for field in ['center_fit','center_and_only_one','shift_and_only_one']])
    traces=[]
    for i in FAIL:
        for f in (17.3,17.7):
            t=roll(i,f)
            lowest=min(t,key=lambda z:z['center_above_floor'])
            print(i,f,lowest,'drop',t[0]['center_above_floor']-lowest['center_above_floor'])
            traces.extend(t)
    table('roll',traces)
if __name__=='__main__':main()
