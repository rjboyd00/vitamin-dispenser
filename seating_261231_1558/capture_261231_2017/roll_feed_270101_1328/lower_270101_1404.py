"""Finite-force moving shelf fitted in the same pocket. Mechanism is represented by a radial prismatic joint."""
from park_270101_1402 import *
@dataclass(frozen=True)
class Tray(Inlet):
    stroke:float=0.
    wait:float=.02
    fall:float=.09
    force:float=.06
    plate:float=1.1
    play:float=.28
    def apply(self,s):
        super().apply(s)
        if not self.stroke:return
        length,half,floor=s.pocket
        assert self.parked==4 and self.clock==0 and self.return_deg==0
        width=half-self.play
        y0=-12.20+self.play;y1=s.face-self.play
        assert floor-self.plate>=14.4 and math.hypot(floor+self.stroke,width)<21.80
        item=ET.fromstring(s.assets[83])
        a=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
        assert abs(a[:,2].max()-floor)<1.e-6
        a[a[:,2]>15,2]-=self.plate
        item.set('vertex',vec(a));s.assets[83]=ET.tostring(item,encoding='unicode')
        for k in [102,103]:
            item=ET.fromstring(s.assets[k])
            v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
            v[np.abs(v[:,2]-floor)<1.e-6,2]-=self.plate
            item.set('vertex',vec(v));s.assets[k]=ET.tostring(item,encoding='unicode')
        idx,=[i for i,q in enumerate(s.mechanism)if 'name="drum"'in q]
        center=(0,(y1+y0)/2,floor-self.plate/2)
        part=box((0,0,0),(width,(y1-y0)/2,self.plate/2))
        plate=moving(axis('decklift',(0,0,1)),[part],c=center,mass=.35,iner=8.).replace('gravcomp="1"','gravcomp="0"')
        assert s.mechanism[idx].count('</body>')==1
        s.mechanism[idx]=s.mechanism[idx].replace('</body>',plate+'</body>')
class Lower(Shift):
    solver=staticmethod(engine(root/'lower_270101_1404.cpp'))
    def __init__(self,*a,profile):
        super().__init__(*a,profile=profile)
        rng=np.random.default_rng(813242+self.key)
        self.errors=np.r_[self.errors,(rng.normal(0,.045)+rng.normal(0,.015,512))*self.meta['stress']]
    def settings(self,c):
        a=self.profile
        return super().settings(c)+[a.stroke,a.wait,a.fall,a.force]
    def trial(self):
        row=super().trial()
        v=self.arrays[3]
        end=bool(v[84]>.25 or v[83]>.25)
        return dict(**row,height_end=v[81],peak_force=v[82],height_turn=v[83],lift_error=end,lift_veto=int(v[85]),
          checked=bool(row['safe_check']and not end and row['park_ok']))
control=Tray('park')
halfway=Tray('short',stroke=2.65,delay=8)
lower=Tray('lift',stroke=5.18,delay=8)
timed=replace(lower,name='early',delay=0,wait=0.,fall=.065)
retard=replace(lower,name='later',delay=15,wait=.070)
wider=replace(lower,name='wider',taper=.275)
trialset=[control,halfway,lower,timed,retard,wider]
if __name__=='__main__':
    batch_run(plans(restricted(C),[0]),'lower_270101_1404.csv.gz',partial(try_all,settings=trialset,engine=Lower),4)

