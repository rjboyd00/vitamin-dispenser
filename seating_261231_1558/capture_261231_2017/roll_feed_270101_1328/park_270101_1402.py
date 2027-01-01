"""Position the rotor before arrival. Keep the jaws and release checks mechanically separate."""
from shape_270101_1328 import *
@dataclass(frozen=True)
class Inlet(Shape):
    parked:int=4
    delay:int=0
    clock:float=0.
    return_deg:float=0.
    taper:float=0.
    rise:float=1.6
    crown:float=0.
    def apply(self,s):
        super().apply(s)
        if self.taper or self.crown:
            length,half,floor=s.pocket
            assert abs(half-3.385)<1.e-4 and half+self.taper<=3.68
            for j in (102,103):
                item=ET.fromstring(s.assets[j])
                v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
                side=np.sign(v[0,0])
                assert abs(np.min(abs(v[:,0]))-half)<1.e-6
                y0,y1=v[:,1].min(),v[:,1].max()
                profile=[(half,floor+self.crown),(4.58,floor+self.crown),(4.58,21.28),(half+self.taper,21.28)]
                if self.taper:profile.append((half+self.taper,floor+self.crown+self.rise))
                item.set('vertex',vec([[side*x,y,z]for y in (y0,y1)for x,z in profile]))
                s.assets[j]=ET.tostring(item,encoding='unicode')
            if self.crown:
                item=ET.fromstring(s.assets[83]);v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
                assert abs(v[:,2].max()-floor)<1.e-6
                v[v[:,2]>15.,2]+=self.crown
                item.set('vertex',vec(v));s.assets[83]=ET.tostring(item,encoding='unicode')
                s.pocket=(length,half,floor+self.crown)
class Shift(Local):
    solver=staticmethod(engine(root/'park_270101_1337.cpp'))
    def __init__(self,*args,profile):
        super().__init__(*args)
        self.profile=profile
    def settings(self,c):
        a=self.profile
        return super().settings(c)+[a.delay,a.clock,a.return_deg]
    def trial(self):
        r=super().trial()
        q=self.arrays[0];n=self.s.n
        a=q[:,self.s.model.joint('drum').qposadr[0]]
        j=r['turn']
        rec=math.degrees(a[j])if j>=0 else ''
        return dict(**r,actual_park=rec,park_ok=j<0 or abs(rec)<.5)
def try_all(job,settings,models=C,offset=121000000,control=guarded,engine=Shift):
    out=[]
    for o in settings:
        out+=simulate(job,[o],models,offset,replace(control,mode=o.parked,after=26 if o.return_deg else 14),partial(engine,profile=o))
    assert len(set(t['pose']for t in out))==1
    return out
original=Inlet('stock',parked=0)
parked=Inlet('park')
wide=Inlet('flare',taper=.275)
after=Inlet('pause',delay=12)
arms=[original,parked,after,wide,replace(wide,name='flare_delay',delay=12),
   replace(wide,name='swept_flare',parked=0),Inlet('raised',crown=.145),
   Inlet('left',clock=-6,delay=8),Inlet('right',clock=6,delay=8),
   Inlet('rock',return_deg=9),Inlet('timing',parked=0,delay=12)]
if __name__=='__main__':
    batch_run(plans(restricted(C),[0]),'park_270101_1402.csv.gz',partial(try_all,settings=arms),6)

