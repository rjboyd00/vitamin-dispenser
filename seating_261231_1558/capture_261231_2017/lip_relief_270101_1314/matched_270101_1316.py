"""Re-test every prior Long strict pass, plus the two stalls and a fixed, outcome-agnostic five-body guardrail."""
from lip_270101_1315 import *
if __name__=='__main__':
    rows=archived()
    jams=[q for q in rows if float(q['opposing_ms'])>500]
    arms.update(back01=(.1,.1,0),back02=(.2,.2,0),back03=(.3,.3,0))
    run([(q,us,name)for q in jams for us in (62.5,31.25)for name in ('back01','back02','back03')],'threshold_270101_1316.csv')
    sample=[q for q in rows if q['strict_broad']=='True']
    assert len(sample)==23
    sample.extend(q for q in rows if q['load']=='pile' and q['rep']=='0' and q['strict_broad']!='True' and int(q['case']) in (3635,11611,1782,2770,6608,7192,4981,11578,6469))
    run([(q,us,name) for q in sample for us in (62.5,31.25)for name in ('stock','back04','floor50')],'comparison_270101_1316.csv')
