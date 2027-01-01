"""Clocked two-row optical veto. Standard library only. Cannot command a dispense."""
from dataclasses import dataclass,field
from math import ceil

@dataclass
class Row:
    pulses:int=0
    lead:int=-1
    end:int=-1
    old:int=0
    touched:int=0
    reentered:int=0
    broken:bool=False
    def observe(self,tick,mask):
        if mask:
            if self.old==0:self.pulses+=1
            if self.lead<0:self.lead=tick
            self.end=tick+1
            self.reentered|=mask&self.touched&~self.old
            self.touched|=mask
            low=mask&-mask
            self.broken|=bool(mask&(mask+low))
        self.old=mask

@dataclass
class Monitor:
    # Timebase in 250 us ticks. Caller must check row diagnostics before arming.
    period:int
    limit:int
    phase:int=0
    upper:Row=field(default_factory=Row)
    lower:Row=field(default_factory=Row)
    healthy:bool=True
    previous:int=-1
    def feed(self,tick,high_mask,low_mask,valid=True):
        if not valid or (self.previous>=0 and tick!=self.previous+1):self.healthy=False
        self.previous=tick
        self.upper.observe(tick,high_mask)
        self.lower.observe(tick,low_mask)
    def verdict(self,turn_ticks,stop_ticks):
        a,b=self.upper,self.lower
        dt=self.period
        lead=(b.lead-a.lead)*dt
        trail=(b.end-a.end)*dt
        span=(a.end-a.lead)*dt
        starts=self.phase+a.lead*dt-turn_ticks
        after=stop_ticks-self.phase-b.end*dt
        status='clear'
        if not self.healthy:status='diagnostic'
        elif turn_ticks<0:status='no_command'
        elif min(a.pulses,b.pulses)<1:status='missing'
        elif max(a.pulses,b.pulses)>1:status='multiple'
        elif starts<2000 or starts>4000:status='unexpected_time'
        elif after<80:status='no_quiet_tail'
        elif min(lead,trail)<=0 or max(lead,trail)>48:status='transit'
        elif a.broken or b.broken:status='split_shadow'
        cap=dt*ceil(self.limit/dt)
        normal=status=='clear'
        fits=span<=cap
        no_return=(a.reentered|b.reentered)==0
        return dict(upper_runs=a.pulses,lower_runs=b.pulses,lead_ms=lead/4,trail_ms=trail/4,span_ms=span/4,
               cap_ms=cap/4,first_ms=starts/4 if a.pulses else None,quiet_ms=after/4 if b.pulses else None,
               single_row=int(a.pulses==1),basic=int(normal),timed=int(normal and fits),
               no_return=int(normal and no_return),strict=int(normal and fits and no_return),
               reason=status if not normal else 'duration' if not fits else 'reentered' if not no_return else 'candidate')
