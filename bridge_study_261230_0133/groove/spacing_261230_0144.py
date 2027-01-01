"""Postprocessing. Separate alignment over the slot from a continuous single-file queue."""
from counts_261230_0143 import HERE, NAMES, read as raw, summarize, clean, json, csv, Counter
from datetime import datetime
def read(lower=.75, upper=1.25):
    data=raw()
    config=json.loads(next(HERE.glob('groove_config*.json')).read_text())
    diameter={c['pill']:c['diameter'] for c in config['configs']}
    for group in data.values():
        for r in group.values():
            r['aligned_prefix']=r['queue']
            if not r['at_top']=='1':continue
            for i in range(2,int(r['queue'])+1):
                gap=(float(r[f'z{i}'])-float(r[f'z{i-1}']))/diameter[r['pill']]
                if not lower<=gap<=upper:
                    r['queue']=str(i-1)
                    break
    return data

if __name__=='__main__':
    data=read()
    relaxed=read(.65,1.5)
    narrow=read(.85,1.15)
    results=[]
    for d in NAMES:
        group=data[d]
        metrics=summarize(group)
        for label,cohort in [('relaxed',relaxed),('narrow',narrow)]:
            variant=summarize(cohort[d])
            for field in ['queue2','queue3','queue4','queue2_first','queue3_first','queue4_first']:
                metrics[field+'_'+label]=variant[field]
        results.append(dict(design=d,**metrics))
        print(d,metrics)
        print(Counter((r['status'],r['drops'],r['queue']) for r in group.values()))
        print('paired clean turns 1',Counter((clean(data['track'][k]),clean(r)) for k,r in group.items() if k[-1]==1))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    with (HERE/f'groove_counts_{stamp}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
