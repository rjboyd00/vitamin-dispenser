"""Mixed-load obstruction tests are diagnostic only. Also export per-insert and per-shape evidence."""
from permit_270101_1319 import *
import results_270101_1320 as metrics
def breakdown(panel,records):
    groups=metrics.group(records,'arm')
    for name,rows in groups.items():
        for template,template_rows in metrics.group(rows,'insert').items():
            for label,data in [('all',template_rows),*metrics.group(template_rows,'shape').items()]:
                result=metrics.totals(panel,name,'all',data)
                solo=[r for r in data if r['counted_one']=='True']
                plates=[r for r in solo if r['shape']in ('oval','caplet')]
                result.update(template=template,shape=label,passes_by_model=len(set(r['case']for r in data if r.get('safe_check',r['intact_check'])=='True')),
                        singles_oval_caplet=len(plates),tilt_over_75=sum(float(r['tilt'])>75 for r in plates),
                        orientation_only=sum(r['diagnosis']=='orientation'for r in solo),rim=sum(r['diagnosis']=='rim'for r in solo),
                        wrong_cross=sum(r['focal_lower']=='False'for r in solo)if panel=='obstacle'else '')
                yield result
if __name__=='__main__':
    models=new_panel()
    run_batch(plans(models,range(2),ls=('mixed',)),'obstacle_270101_1323.csv.gz',
              partial(pair,models=models,offset=155000000,include_ref=True),6)
    challenge=metrics.load('obstacle',240)
    c=metrics.load('transfer',1080)+metrics.load('pace',1080)+metrics.load('local',540)
    d=metrics.load('fresh',648)
    output=[q for label,data in [('C',c),('D',d),('obstacle',challenge)]for q in breakdown(label,data)]
    metrics.write('by_shape_270101_1323.csv',output)
    for a,r in metrics.group(challenge,'arm').items():
        print(metrics.totals('obstacle',a,'mixed',r),sum(q['counted_one']=='True' and q['focal_lower']=='False' for q in r))
    rows=[q for q in c+d if q['arm']=='local'and q['insert']=='7962'and q['counted_one']=='True'and q['shape']in ('oval','caplet')]
    fields='case insert seed pose rep load us shape arm turn tilt yaw angle rim diagnosis contact_45 pinch_flag counted_one intact_check'.split()
    metrics.write('edge_rolls_270101_1323.csv',[{k:q[k]for k in fields}for q in rows])

