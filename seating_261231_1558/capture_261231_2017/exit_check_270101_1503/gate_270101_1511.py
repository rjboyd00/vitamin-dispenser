"""One-shot optical fault monitor at 2 kHz. All returned results are advisory. No hardware control."""
from dataclasses import dataclass

@dataclass
class CurtainCheck:
    sample:int=-1
    first:int=-1
    end:int=-1
    turn:int=-1
    failure:str=''
    armed:bool=False
    complete:bool=False
    def fault(self,message):
        if not self.failure:self.failure=message
    def arm(self,off_mask,on_mask):
        # Each bit is one receiver, set only when light is detected.
        if self.armed or self.complete or off_mask!=0 or on_mask!=511:self.fault('bad reference')
        self.armed=True
    def read(self,tick,light_mask,turn_edge=False,healthy=True):
        # Tick 0 is the first sample. One synchronized snapshot every 0.5 ms.
        if self.failure:return
        if not self.armed or self.complete or not healthy or tick!=self.sample+1 or not 0<=light_mask<=511:
            self.fault('missing or invalid frame');return
        self.sample=tick
        if turn_edge:
            if self.turn>=0:self.fault('repeated turn');return
            self.turn=tick
        mask=light_mask^511
        if mask:
            if self.turn<0 or tick-self.turn<1000:self.fault('early');return
            if self.end>=0:self.fault('multiple');return
            if mask&(mask+(mask&-mask)):self.fault('split shadow');return
            if self.first<0:self.first=tick
            if tick-self.first>=39:self.fault('long interruption');return
        elif self.first>=0 and self.end<0:self.end=tick
        if self.turn>=0 and self.first<0 and tick-self.turn>=2000:self.fault('missing')
    def finish(self,isolated=False,off_mask=None,on_mask=None):
        # Call after the feed is physically isolated. Keep the cup locked and weigh separately.
        if not isolated or off_mask!=0 or on_mask!=511:self.fault('incomplete')
        if self.end<0 or self.sample-self.end<40:self.fault('quiet window')
        if self.complete:self.fault('repeated finish')
        self.complete=True
        return self.failure or 'optical candidate'
