"""Hold the motor torque between 250 microsecond updates. Also observe contacts at every solver step."""
from drive_261229_2305 import Axial, Monitor, mj, np
from sensitivity_261230_0207 import FRESH, Sensitivity, change, experiment

class HeldMotor(Axial):
    def advance(self, goal, speed):
        period = round(self.cfg['motor_period'] / self.dt)
        assert period in (1,2,4) and not self.s.sliding and not any(self.tools)
        if self.steps % period == 0:
            tq = super().advance(goal, speed)
        else:
            # Only the torque is held. Keep the existing vibration, outlet, and force clocks.
            self.shake(goal)
            tq = float(self.d.qfrc_applied[0])
            mj.mj_step(self.m, self.d)
            self.steps += 1
            if self.steps % round(.001/self.dt) == 0: self.mon.observe(.001)
            if self.steps % round(.005/self.dt) == 0:
                self.departed.update(np.flatnonzero(self.s.q[:,2] < -32).tolist())
        self.continuous.observe(self.dt)
        self.observed_steps += 1
        return tq

class Clocked(Sensitivity, HeldMotor):
    def __init__(self, *args):
        super().__init__(*args)
        self.continuous = Monitor(self.s)
        self.observed_steps = 0

    def reset_cycle(self):
        super().reset_cycle()
        if hasattr(self,'continuous'): self.continuous.reset()

    def extra(self):
        assert self.observed_steps == self.steps
        return dict(super().extra(),dense_opposing_N=round(self.continuous.load,5),
                    dense_pinch_ms=round(1000*self.continuous.longest[1],5))

if __name__=='__main__':
    cases=[]
    for p in FRESH:
        for n in (1,2,4):
            c=change(p,'G140-L04','fine')
            c.update(step=.00025/n,motor_period=.00025,name=f'clock{n}',change='fixed_motor')
            cases.append(c)
    experiment('clocks',cases,[8601,8602],2,Clocked,12)
