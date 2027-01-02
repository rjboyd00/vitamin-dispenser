"""Explore two intermediate outlet heights and a firmer damping assumption after initial screen."""
from tray_270101_1608 import *
class Mid(Tray):
    def __init__(self,job,arm):
        super().__init__(job,arm)
        if arm.soft:self.s.model.geom_solref[self.first:self.first+5]=[.001,.44]
def compare_heights(job):
    surfaces=[Receiver(name,options[3],z,soft) for name,z,soft in (
        ('mid4',-4.,False),('mid4Damp',-4.,True),('mid11Damp',-11.,True))]
    rows=[Mid(job,t).log()for t in surfaces]
    assert len({r['launch']for r in rows})==len({r['signals']for r in rows})==1
    return rows
if __name__=='__main__':
    keys=list(dict.fromkeys((int(t['case']),t['load'],0,62.5,1)for t in read_data(CELL,'catch')))
    assert len(keys)==91
    run_batch(keys,CELL/'heights_270101_1612.csv.gz',compare_heights,4)

