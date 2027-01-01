"""Horizontal open shell around Y. Keep the same tangent height and the same approach."""
from fresh_261230_0138 import *
from math import cos,sin,pi,acos,sqrt
from layout_261230_0026 import SIZES

def pipe(p,style='half',a='still',b='free',**opts):
    c=plan(p,a,b,**opts)
    D=SIZES[c['drum']][-1]
    ri=D/2+.65
    arc={'half':180,'lip':222,'shallow':138}[style]
    R=ri+1.45
    assert 2*ri*cos(math.radians((arc-180)/2))>D+.25
    c.update(hub_z=22-R,outer=R,inner=ri,bore=R+.50,shell=arc,seat=22-R-ri,
             name=f'{style}.{a}.{b}',cavity=style)
    return c

class Pipe(HoistWheel):
    def funnel(self):
        # Keep the bottle and end guides unchanged. Replace the original bore housing.
        self.upper_only=True
        super().funnel()
        self.upper_only=False
        c=self.c
        z0,B=c['hub_z'],c['bore']
        self.outlet=min(B-.50,5.30)
        for k in (-1,1):
            points=c['left' if k<0 else 'right']
            w=abs(points[0][0])
            top=z0+sqrt(B*B-w*w)
            for (x,z),(u,v) in zip([(k*w,top)]+points[1:-1],points[1:]):
                self.prism([(x,z),(u,v),(k*31,v),(k*31,z)])
            # Outlet slightly wider than the admission port. Symmetric transition to 14 mm.
            alpha=-acos(self.outlet/B)
            xout,zout=self.outlet,z0+B*sin(alpha)
            for t,f in zip(np.linspace(alpha,acos(w/B),17)[:-1],np.linspace(alpha,acos(w/B),17)[1:]):
                poly=[(k*B*cos(j),z0+B*sin(j)) for j in [t,f]]
                self.prism([*poly,(31*k,poly[1][1]),(31*k,poly[0][1])])
            self.prism([(k*xout,zout),(k*7,-1),(k*31,-1),(k*31,zout)])
            self.box(k*19,0,-16,12,15.2,15)
    def prism(self,poly,*args):
        if not self.upper_only:super().prism(poly,*args)
    def box(self,x,y,z,*args,**kwargs):
        if self.upper_only and abs(x)==19 and z<0:return
        super().box(x,y,z,*args,**kwargs)
    def drive(self):
        # Retain the same balanced, reflected rotor inertia and auxiliary drive bodies.
        c=self.c
        i=len(self.g)
        super().drive()
        s=next(j for j in range(i+1,len(self.g)) if self.g[j].startswith('</body>'))
        tail=self.g[s:]
        self.g[i:]=[self.g[i].replace('name="wheel"',f'name="wheel" pos="0 0 {c["hub_z"]}"')]
        h=c['span']/2; R=c['outer']; r=c['inner']
        half=c['shell']*pi/360
        angles=np.linspace(-pi/2-half,-pi/2+half,1+math.ceil(c['shell']/9))
        for u,v in zip(angles,angles[1:]):
            self.prism([(d*cos(t),d*sin(t)) for d,t in ((r,u),(R,u),(R,v),(r,v))],-h,h)
        for k in (-1,1):
            w=(c['body_width']-c['span'])/4
            self.g.append(f'<geom type="cylinder" size="{R} {w}" pos="0 {k*(h+w)} 0" euler="1.570796327 0 0"/>')
        self.g.extend(tail)

class PipeTrial(HoistTrial):
    geometry=Pipe
    def __init__(self,c,*args):
        super().__init__(c,*args)
        assert abs(self.d.xpos[1,2]-c['hub_z'])<1e-6
    def radial(self):
        r=super().radial()
        r['near_aligned']=int(self.reached and r['lowest_z']<=25 and r['lowest_deg']<=15)
        return r

if __name__=='__main__':
    cases=[pipe(p,k) for p in FRESH for k in ['half','lip','shallow']]
    experiment('tube',cases,range(7101,7109),2,PipeTrial,8)
