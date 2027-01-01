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
        self.box(0,-17.2,-1.0,31,2,30)
        self.box(0,-(h+15.2)/2,25.8,31,(15.2-h)/2,3.2)
        levels=[(-73.2,c['lip_z']+c['grade']*(73.2-h)),(-h,c['lip_z'])]
        self.hull([(x,y,t) for y,z in levels for x in (-16,16) for t in (23,z)])
        if c['name'].split('.')[0]=='roof':
            # A short covered section limits bypass over the top of the V.
            a=c.get('roof_path',[(-40,21),(-30,13.5),(-h,13.5)])
            for (y0,n0),(y1,n1) in zip(a,a[1:]):
                self.hull([(x,y,t) for x in (-16,16) for y,n in [(y0,n0),(y1,n1)]
                           for t in [c['lip_z']+c['grade']*(-y-h)+n,88]])
        for k in (-1,1):
            self.box(k*18,(h-73.2)/2,55.5,2,(73.2+h)/2,32.5)
            if c['bank']>0:
                w=c['flat_half']
                self.hull([(k*x,y,a) for y,z in levels for x,a in
                           [(w,z),(16,z),(16,z+c['bank']*(16-w))]])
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

class RailTrial(ActiveTrial):
    geometry=Slide
    def __init__(self,c,q,seed,capture=False):
        moved=q.copy()
        moved[:,:3]+=c['offset']
        super().__init__(c,moved,seed,capture)
        import hashlib
        self.startsig=hashlib.sha256(q.tobytes()).hexdigest()
        self.sealed=False # independent checks for the longer enclosure below
        self.leading={}
        self.passed=set()
        self.lane_dir=np.array([0.,1.,-c['grade']])/math.hypot(1,c['grade'])
    def reset_cycle(self):
        super().reset_cycle()
        self.entered=[]
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.steps%round(.001/self.dt)==0:
            centers=self.s.q[:,:3]
            x,y,z=centers.T
            for i in np.flatnonzero((z<-29)&(z>-36)):
                if i not in self.chute:
                    assert abs(x[i])<=7 and abs(y[i])<=15.2 and z[i]>=-31
                    self.chute[i]=[round(float(v),5) for v in (self.d.time,*centers[i])]
            assert not np.any((z>-29)&((abs(x)>31)|(y>21)|(y<-80)|((z<22)&(y<-16))))
            # First passage of each center at 12 mm before the lip.
            for i in np.flatnonzero(y>=-self.cfg['lane']/2-12):
                if i in self.passed:continue
                self.passed.add(int(i))
                axis=orientations(self.s.q[[i]])[0,:,2]
                angle=math.degrees(math.acos(min(1.,abs(float(self.lane_dir@axis)))))
                self.leading[int(i)]=round(angle,4)
                self.entered.append(round(angle,4))
        return tq
    def extra(self):
        return dict(super().extra(),entries=len(self.entered),lined=sum(a<=15 for a in self.entered),
                    approach_deg=' '.join(map(str,self.entered)))
    def run(self,*a):
        rows=super().run(*a)
        assert self.departed==self.chute.keys()
        import json
        for ix,r in enumerate(rows):
            r['chute_txyz']=json.dumps({str(i):self.chute[int(i)] for i in r['exits'].split()})
            if ix==0:
                # Include first passages during the initial 0.48 s settling interval.
                n=len(self.leading)-sum(t['entries'] for t in rows[1:])
                vals=list(self.leading.values())[:n]
                r.update(entries=n,lined=sum(v<=15 for v in vals),approach_deg=' '.join(map(str,vals)))
        return rows

if __name__=='__main__':
    cases=[rail(p,k) for p in FRESH for k in ('flat','vee','channel','roof')]
    experiment('rail',cases,range(7101,7105),2,RailTrial,6)
