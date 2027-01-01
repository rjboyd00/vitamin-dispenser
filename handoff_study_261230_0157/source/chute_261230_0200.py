"""End feed. Compare a flat slide, a V trough, and a narrow flat with steep shoulders."""
from fresh_261230_0138 import *
from contact_261229_2305 import Mechanics
from math import acos,cos,sin,sqrt

def rail(p,k):
    c=plan(p,'still','free')
    flat,slope={'flat':(16,0.),'vee':(.2,1.0),'channel':(3.9,2.0),'roof':(.2,1.0)}[k]
    c.update(name=k,flat_half=flat,bank=slope,offset=[0.,-58.,36.],grade=.55,lip_z=29.)
    return c

class Slide(Wheel):
    def funnel(self):
        c=self.c
        h=c['lane']/2
        self.g.append('<frame pos="0 -58 36">')
        self.loading=True
        Mechanics.funnel(self)
        self.g.pop()
        self.loading=False
        self.box(0,0,110,27,27,2)
        for k in (-1,1):self.box(22.5*k,0,54,8.5,15.2,2)
        self.g.append('</frame>')
        # Close the reservoir. The feeder floor slopes toward positive Y.
        self.box(0,(-42.8+h)/2,90,31,(42.8+h)/2,2)
        self.box(0,-75.2,54,31,2,34)
        self.box(0,h+2,55.3,31,2,32.7)
        self.box(0,17.2,10.5,31,2,41.5)
        lip=c['lip_z']
        self.box(0,-17.2,(lip-31)/2,31,2,(lip+31)/2)
        self.box(0,-(h+15.2)/2,(lip+22.6)/2,31,(15.2-h)/2,(lip-22.6)/2)
        L=c['toe_len']
        def bed(y):
            d=-y-h
            return lip+c['grade']*max(0,d-L)+c['toe_grade']*min(d,L)
        assert bed(-73.2)+c['bank']*(16-c['flat_half'])<88
        ys=[-73.2,-h-L,-h] if L else [-73.2,-h]
        for y0,y1 in zip(ys,ys[1:]):
            levels=[(y0,bed(y0)),(y1,bed(y1))]
            self.hull([(x,y,t) for y,z in levels for x in (-16,16) for t in (23,z)])
            if c['bank']>0:
                w=c['flat_half']
                for k in (-1,1):
                    self.hull([(k*x,y,a) for y,z in levels for x,a in
                               [(w,z),(16,z),(16,z+c['bank']*(16-w))]])
        if c['roof_path']:
            # All three walls are fixed and form one housing. Split at changes of slope.
            for (y0,n0),(y1,n1) in zip(c['roof_path'],c['roof_path'][1:]):
                yp=[y0,-h-L,y1] if y0<-h-L<y1 else [y0,y1]
                for u,v in zip(yp,yp[1:]):
                    self.hull([(x,y,t) for x in (-16,16) for y in (u,v)
                               for t in [bed(y)+n0+(n1-n0)*(y-y0)/(y1-y0),88]])
        for k in (-1,1):
            self.box(k*18,(h-73.2)/2,55.5,2,(73.2+h)/2,32.5)
            side=c['left' if k<0 else 'right']
            r=abs(side[0][0])
            # Same straight vertical throat. Its rear wall stops at the end-feed lip.
            for (x,z),(u,v) in zip([(k*r,sqrt(22.5**2-r*r))]+side[1:-1],side[1:]):
                self.prism([(x,z),(u,v),(k*31,v),(k*31,z)],-h,h)
            self.box(k*(r+31)/2,0,22.3,(31-r)/2,15.2,.3)
            a,b=-acos(7/22.5),acos(r/22.5)
            for t,f in zip(np.linspace(a,b,22)[:-1],np.linspace(a,b,22)[1:]):
                q=[(k*22.5*cos(j),22.5*sin(j)) for j in (t,f)]
                self.prism([*q,(k*31,q[1][1]),(k*31,q[0][1])])
            self.box(k*19,0,(-31+22.5*sin(a))*.5,12,15.2,(31+22.5*sin(a))*.5)
        self.box(0,0,-54,70,70,2)

