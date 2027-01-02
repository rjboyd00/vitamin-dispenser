"""A dry-fit lower frame with bilateral ledges and guide rails. Retains the original contact faces."""
import fixture_270101_1604 as fixture
from fixture_270101_1604 import *
from scipy.optimize import brentq
from check_270101_1605 import evaluate

@dataclass(frozen=True)
class Guided(Coupon):
    def floor(self,sweep=False,handle=False):
        b=self.travel if sweep else 0
        return join(super().floor(sweep,handle),box((-4.58,4.58),(self.front,self.tail+b),(12.95,17.7)))
    def frame(self):
        pieces=[super().frame()]
        for s in (-1,1):
            pieces.extend([box(symmetric(3.95,7.,s),(-12.375,self.stop),(10.,12.95)),
                           box(symmetric(4.90,7.,s),(-12.375,self.stop),(12.95,18.70)),
                           box(symmetric(3.95,4.90,s),(-12.375,self.back),(17.90,18.70))])
        return join(*pieces)
    def limits(self):
        plate=self.floor()
        # Closed body only. No handle contact to constrain yaw. Use the rotated leading corner
        # and the side section at the fixed rear end as the two limiting contacts.
        length=self.back-self.front;center=(self.front+self.back)*.5
        def ends(t):
            front=4.58*math.cos(t)+length*.5*math.sin(t)
            back=4.58/math.cos(t)+length*.5*math.tan(t)
            return front,back
        yaw=brentq(lambda t:sum(ends(t))-9.8,0.,.08)
        offset=4.9-ends(yaw)[0]
        def yawed(t):
            return plate.rotate((0,center,0),(0,center,1),math.degrees(t)).translate((offset,0.,0.))
        full=yawed(yaw)
        cap=box((-7,7),(-14.8,-12.375),(10,22))
        assert interference(full,self.frame())<1.e-6
        assert interference(yawed(yaw+.001),self.frame())>.00001
        assert interference(full,self.lid())<1.e-6
        def pitched(t):
            return plate.translate((.02,0.,0.)).rotate((0,self.back,12.95),(1,self.back,12.95),-math.degrees(t))
        pitch=brentq(lambda t:length*math.sin(t)+4.75*(math.cos(t)-1)-.20,0.,.05)
        assert interference(pitched(pitch),self.frame())<1.e-6
        assert interference(pitched(pitch+.001),self.frame())>.00001
        assert pitched(pitch).distance(self.lid())>.149
        return dict(yaw_deg=math.degrees(yaw),yaw_nose_offset_mm=offset+length*.5*math.sin(yaw),yaw_cap_gap_mm=full.distance(cap),
               pitch_deg=math.degrees(pitch),at_pitch_lid_gap_mm=pitched(pitch).distance(self.lid()))
def main():
    fixture.TAG='270101_1610'
    model=Guided()
    result=dict(limits=model.limits(),housing=evaluate(model))
    D=model.frame();U=model.lid();T=model.floor(handle=True)
    swept=model.floor(sweep=True,handle=True)
    assert max(interference(D,U),interference(D,swept),interference(swept,U))<1e-7
    path=box((-3.385,3.385),(-12.375,3.105),(-32.,21.28))
    for s in [D,U,T.translate((0,model.travel,0))]:
        assert interference(s,path)<1.e-7
    assert interference(T,Coupon().floor(handle=True))>=Coupon().floor(handle=True).Volume()-1e-6
    result['guided_base']=save('guided_base',D)
    result['guided_pull']=save('guided_pull',T)
    save('guided_closed',cq.Compound.makeCompound([D,U,T]),3)
    save('guided_open',cq.Compound.makeCompound([D,U,T.translate((0,model.travel,0))]),3)
    print(result['limits'])
    with (ROOT/'guided_270101_1610.json').open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
