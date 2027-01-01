"""Numerical virtual coupon tests. No measured shell-force or printer data are inferred."""
from compare_261230_1443 import *
from itertools import product

CONFIG=DATA['configs']['G140-L04']['size00']
PLANE=solid(list(product([-200,200],[-200,200],[-20,0])),0,59)
r=CONFIG['diameter']/2
h=CONFIG['length']/2-r
def bench(s,test,angle=None):
    g=-9810
    if test=='impact':
        a=math.radians(angle)
        axis=[math.cos(a),0,math.sin(a)]
        z=r+h*math.sin(a)
        duration=.012
        vx,vy,vz,wy,g=0,0,-400,0,0
    elif test=='rolling':
        axis=[0,1,0]; z=r
        vx,vy,vz,wy=150,0,0,150/r
        duration=.09
    else:
        axis=[1,0,0]; z=r
        vx,vy,vz,wy=400,0,0,0
        duration=.04
    body=text([0,0,z,*axis,vx,vy,vz,0,wy,0])
    d=invoke(s.header(CONFIG,1,mode=1)+body+text([1])+PLANE+s.laws()+text([0,0,g,duration]))
    last=d[-1]; v=float(last['vx'])
    if test=='impact':
        actual=float(last['vz'])/400
        wanted=s.pad_e
    elif test=='rolling':
        # Rolling energy lost per unit distance, divided by body weight.
        icyl=2*h/(2*h+4*r/3)
        actual=(150**2-v**2+(icyl*.5+(1-icyl)*.4)*(150**2-(r*float(last['wy']))**2))/(2*9810*float(last['x']))
        wanted=s.pad_rr
    else:
        actual=(400-v)/(duration*9810)
        wanted=s.pad_mu
    return dict(test=test,us=s.us,angle_deg=angle,setting=wanted,observed=actual,
                error=actual-wanted,peak_mm=float(last['peak_mm']))
if __name__=='__main__':
    rows=[]
    laws={'reference':(.65,.30,8000,.008),'damped':LOW,'smooth':FACE,'elastic':CASES['elastic'],'mild':MILD}
    for name,law in laws.items():
        for step in (25,12.5,5):
            pad=setting('1',law,step)
            for angle in (90,0,1,5):
                rows.append(dict(case=name,**bench(pad,'impact',angle)))
            for test in ('slide','rolling'):
                rows.append(dict(case=name,**bench(pad,test)))
    dest=ROOT/'validation'/f'coupon_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for r in rows:
        if r['us']==12.5:print(r['case'],r['test'],r['angle_deg'],round(r['observed'],4))
