"""Fixed angled feed into one level cradle. All lengths in mm. All timing in seconds."""
from chute_261230_0200 import *
from rail_261230_0142 import RailTrial
from layout_261230_0026 import SIZES
from tally_261230_0135 import ROOT
import itertools,json,hashlib

def pool():
    # Descriptors are approach slope, tip slope, tip length, release Z, bank,
    # floor half-width, extra roof height over a tangent cylinder, and roof entrance.
    rng=np.random.default_rng(42631)
    shapes=[(.60,.2),(1.,.2),(1.2,1.8),(.85,2.7),(1.25,3.4)]
    candidates=[]
    for slope,(toe,L),z,(bank,w),gap,entry in itertools.product(
           [.39,.52,.64],[(None,0),(.14,10),(.28,16),(.45,12)],[24.5,27.,29.5,32.],
           shapes,[1.4,3.0,4.6],[19.,24.]):
        tip=slope if not L else toe
        if tip>slope or z+slope*(73.2-11.775-L)+tip*L+bank*(16-w)>87.8:continue
        candidates.append((slope,tip,L,z,bank,w,gap,entry))
    chosen=rng.choice(len(candidates),size=160,replace=False)
    return {f'G{i:03d}':candidates[k] for i,k in enumerate(chosen)}

DESIGNS=pool()
def make(p,name,parameters=None,**opts):
    c=rail(p,'roof')
    h=c['lane']/2
    if name in ['flat','open','low','high']:
        g=tip=.55; L=0; z=29.; bank=0 if name=='flat' else 1.; w=16 if name=='flat' else .2
        clearance=0; entry=21.;gap={'flat':0.,'open':0.,'low':13.5,'high':15.5}[name]
    else:
        g,tip,L,z,bank,w,clearance,entry=parameters or DESIGNS[name]
        radius=SIZES[c['drum']][-1]*.5
        # Vertical clearance for a nominal-radius cylinder parallel to the steepest section.
        norm=math.hypot(1,g)
        gap=round(radius*norm+max(radius*norm,radius*math.hypot(norm,bank)-bank*w)+clearance,4)
    c.update(name=name,grade=g,toe_grade=tip,toe_len=L,lip_z=z,bank=bank,flat_half=w,gap_z=gap,
             roof_path=[[-40,entry],[-30,gap],[-h,gap]] if gap else [],extra_clearance=clearance)
    c.update(opts)
    return c

class Handoff(RailTrial):
    geometry=Slide
    def __init__(self,c,q,seed,capture=False):
        self.bound=-c['lane']/2
        self.probe=np.array([0.,1.,-c['toe_grade']])/math.hypot(1,c['toe_grade'])
        self.r=c['diameter']/2;self.half=(c['length']-c['diameter'])/2
        self.last=None
        self.arrivals={}
        self.due=[]
        super().__init__(c,q,seed,capture)
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.steps%round(.002/self.dt)==0:
            q=self.s.q
            y=q[:,1]
            # Analytic capsule support on Y. MuJoCo contact uses the faceted shell.
            axial_y=2*(q[:,5]*q[:,6]-q[:,4]*q[:,3])
            support=self.half*abs(axial_y)+self.r
            dist=y-self.bound
            values=np.array([dist+support,dist,dist-support])
            if self.last is not None:
                for event,i in zip(*np.nonzero((values>=0)!=(self.last>=0))):
                    if i in self.departed:continue
                    i=int(i);t=float(self.d.time-.002*values[event,i]/(values[event,i]-self.last[event,i]))
                    item=self.arrivals.setdefault(i,{})
                    if values[event,i]<0:
                        if event==1:item['reverse']=item.get('reverse',0)+1
                        continue
                    tag=('nose','center','tail')[event]
                    if tag in item:continue
                    item[tag]=round(t,6)
                    if event==1:
                        axis=orientations(q[[i]])[0,:,2]
                        item.update(shaft=self.axis(i),tip=round(math.degrees(math.acos(min(1.,abs(self.probe@axis)))),3),
                                    speed=round(float((values[event,i]-self.last[event,i])/.002),2),
                                    z=round(float(q[i,2]),3),x=round(float(q[i,0]),3))
                        self.due.append(i)
            self.last=values
        return tq
    def radial(self):
        r=super().radial()
        i=int(r['candidate'])
        a=self.arrivals.get(i,{})
        first=next((j for j in self.due if j not in self.departed),-1)
        b=self.arrivals.get(first,{})
        r.update(first_lip=first,first_angle=b.get('shaft',''),first_tip=b.get('tip',''),
                 candidate_angle=a.get('shaft',''),lip_time=a.get('center',''),tail_clear=int('tail' in a),
                 lip_to_close=round(self.d.time-a['center'],5) if 'center' in a else '',
                 lip_matches=int(r['seated'] and i==first),at_close=json.dumps(self.arrivals,separators=(',',':')))
        return r
    def extra(self):
        return dict(super().extra(),at_end=json.dumps(self.arrivals,separators=(',',':')))

if __name__=='__main__':
    cases=[make(p,k) for k in [*DESIGNS,'flat','open','low','high'] for p in FRESH]
    experiment('screen',cases,[8101],1,Handoff,14)
