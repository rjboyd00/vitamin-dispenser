"""Replace the two vertical pocket fences by angled inside faces. Keep all changes within the previous pocket."""
from repeat_270101_1416 import *
from fixture_261231_1615 import vec
@dataclass(frozen=True)
class Seat(Inlet):
    bank_slope:float=1.
    toe:float=2.55
    customize:bool=False
    gap:float=.16
    trim:float=0.
    def apply(self,s):
        super().apply(s)
        length,half,floor=s.pocket
        assert abs(half-3.385)<1e-5 and self.taper==0
        xz=s.vs[0][:,:2].copy()
        xz[:,0]-=(xz[:,0].max()+xz[:,0].min())/2;xz[:,1]-=xz[:,1].min()
        intercept=np.max(np.abs(xz[:,0])-self.bank_slope*xz[:,1])
        toe=intercept+self.gap*math.hypot(1,self.bank_slope)if self.customize else self.toe
        high=(half-toe)/self.bank_slope
        assert .03<high<5.17
        s.bank_specs=(toe,high,(toe-intercept)/math.hypot(1,self.bank_slope))
        for k in (102,103):
            item=ET.fromstring(s.assets[k]);v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
            side=np.sign(v[0,0])
            # Replace the flat inner wall by a fillet approximated as a single bevel plane.
            p=[(toe,floor),(4.58,floor),(4.58,21.28),(half,21.28),(half,floor+high)]
            item.set('vertex',vec([[side*x,y,z]for y in (v[:,1].min(),v[:,1].max())for x,z in p]))
            s.assets[k]=ET.tostring(item,encoding='unicode')
class Measure(Shift):
    def trial(self):
        r=super().trial()
        toe,h,slack=self.s.bank_specs
        return dict(**r,flat_width=2*toe,bevel_height=h,centered_slack=slack,
              fit_tenth=bool(slack>=.10-1e-7),fit_quarter=bool(slack>=.25-1e-7))
steps=[Seat('shared45'),Seat('shared63',bank_slope=.5,toe=2.77),
       Seat('matched45',customize=True),Seat('matched63',customize=True,bank_slope=.5),
       Seat('soft45',customize=True,gap=.26),Seat('tight45',customize=True,gap=.08),
       Seat('shallow',customize=True,bank_slope=2.),Seat('bridge',customize=True,bank_slope=.3)]
if __name__=='__main__':
    batch_run(plans(restricted(C),[0]),'seat_270101_1428.csv.gz',partial(try_all,settings=steps,engine=Measure),4)

