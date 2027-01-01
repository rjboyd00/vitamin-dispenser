"""Official scoring and first-failure priority plus instrumented replay summary."""
from score_270101_1203 import *
import check_270101_0206 as official
first=[r for r in read(D.parent/'tipping_270101_1132/rollers_270101_1135.csv.gz')if r['variant']=='long']
first+=read(D/'runs_270101_1201.csv.gz')
fine=read(D/'substep_270101_1203.csv.gz')
trains=official.train(first)
report=dict(primary=official.compare(trains,baseline='long'),fine=official.compare(official.train(fine),baseline='long'))
for level,rs in [('primary',first),('fine',fine)]:
    for k,g in official.group(rs,'case rep prior cmd load us').items():
        assert len({r['sensor_config']for r in g})==1
    for k,d in report[level].items():print(level,k,d['first'],d['passed'],d['stops'],d['bounds'],d['min_clearance'])
report['diagnosis']={}
contacts=read(D/'contacts_270101_1204.csv.gz')
assert len(contacts)==106
for arm,d in report['primary'].items():
    tags={(r['case'],r['load'],r['rep'])for r in trains if r['variant']==arm and r['outcome']=='guide'}
    rows=[r for r in contacts if r['variant']==arm and (int(r['case']),r['load'],int(r['rep']))in tags]
    assert len(rows)==len(tags)==d['stops']['guide']
    def limiting(r):
        key=min([k for k in r if k.endswith('_axial_weight')],key=lambda k:float(r[k]))
        return 'wall' if key.startswith(('flare','neck'))else key.split('_')[0]
    a=dict(total=len(rows),largest_resistance=Counter(map(limiting,rows)),upright=sum(float(r['flat_deg'])>60 for r in rows),still=sum(float(r['range_mm'])<.1 for r in rows),dual=sum(float(r['dual_ms'])>=119.99 for r in rows),max_force_error=max(float(r['force_error_N'])for r in rows))
    report['diagnosis'][arm]=a
    print(arm,a)
(D/'results_270101_1205.json').open('x').write(json.dumps(report,indent=2))
