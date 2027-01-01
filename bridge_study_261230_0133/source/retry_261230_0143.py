"""Allow one more load interval after an incomplete optical pattern. Do not assume perfect seat detection."""
from fresh_261230_0138 import *
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'interlock'))
import beams_261230_0137 as optics
optics.BEAMS=np.array([[0.,y,18.] for y in (-7.5,0,7.5)])

class Retry(HoistTrial):
    def reset_cycle(self):
        super().reset_cycle()
        self.tried=self.blocked=False
        self.first_mask=self.last_mask='---'
    def beams(self):
        chords=optics.OpticalTrial.chords(self,self.cfg['r'])
        return ''.join('1' if x else '0' for x in (chords>0).any(axis=1))
    def withdraw(self,goal):
        self.released=self.d.time
        super().hold(goal,.19)
    def hold(self,goal,dur):
        if dur!=self.cfg['dwell']:return super().hold(goal,dur)
        # Park the entrance paddle on the first pass.
        old=self.tools
        self.tools=[None,old[1]]
        super().hold(goal,dur)
        self.tools=old
        self.first_mask=self.last_mask=self.beams()
        if self.first_mask=='111':return
        self.tried=True
        self.withdraw(goal)
        self.released=None
        self.t0=self.d.time
        super().hold(goal,dur)
        self.last_mask=self.beams()
        self.blocked=self.last_mask!='111'
    def partturn(self,goal):
        if self.blocked:
            self.closing=None
            self.withdraw(self.base)
            return 'inhibit'
        return super().partturn(goal)
    def extra(self):
        return dict(super().extra(),retry=int(self.tried),pass1=self.first_mask,pass2=self.last_mask)
if __name__=='__main__':
    cases=[plan(p,a,b) for p in FRESH for a,b in [('still','free'),('rake','free'),('rake','hoist')]]
    experiment('retry',cases,range(7101,7105),2,Retry,6)
