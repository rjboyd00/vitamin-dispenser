"""Sensitivity of the three first-request regressions to smaller integration steps."""
import refine_270101_1550 as refine
from exceptions_270101_1556 import compare
door=refine.door
if __name__=='__main__':
    door.w.batch.ROOT=door.OUT
    jobs=[(int(r['case']),r['load'],int(r['rep']),us)for r in compare()
          if r['variant']=='open135' for us in [31.25,15.625]]
    assert len(jobs)==6
    door.w.sweep('focus_270101_1556.csv.gz',refine.check,jobs,4)

