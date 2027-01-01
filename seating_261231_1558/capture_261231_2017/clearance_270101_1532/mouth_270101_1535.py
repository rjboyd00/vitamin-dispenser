"""Assign new bank profiles directly to the original two asset slots so force maps stay aligned."""
from guide_270101_1534 import *
@dataclass(frozen=True)
class Bank(Guide):
    foot:float=1.8
    rise_per_mm:float=1.2
    def apply(self,s):
        super().apply(s)
        for j,sign in enumerate((-1,1)):
            original=ET.fromstring(s.assets[3+j])
            v=[]
            for y,h in [(-21.675,27.2),(-12.675,24.)]:
                w=self.foot
                v.extend([[sign*x,y,z]for x,z in [(w,h),(16,h),(16,h+self.rise_per_mm*(16-w))]])
            original.set('vertex',vec(v));s.assets[3+j]=ET.tostring(original,encoding='unicode')
mouths=geometry[:12]+[Bank('broad',foot=2.85),Bank('shallow',rise_per_mm=.5)]+geometry[14:]
if __name__=='__main__':
    run_study(plans(learn_ids,[0]),'mouth_270101_1535',lambda job:compare(job,mouths,438000000,impl=Motion),6)
