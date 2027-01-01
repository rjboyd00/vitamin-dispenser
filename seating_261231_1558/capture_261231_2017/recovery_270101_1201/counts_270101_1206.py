"""Verify unchanged controls and pair by case, load, repeat, timestep, launch, and optical configuration."""
from check_270101_0206 import *
here=Path(__file__).resolve().parent
def readrows(name):
    with gzip.open(name,'rt')as f:return list(csv.DictReader(f))
def measure(rows,archive,write=True):
    baseline={(r['tag'],r['cmd']):r for r in readrows(archive)if r['variant']=='long'}
    same=0
    for r in rows:
        if r['variant']=='long':
            old=baseline[(r['tag'],r['cmd'])]
            for k in 'variant cmd wanted load tag pose unit sensor_config trigger_s outcome confirmed through numerical wrong drive_ok gap flat_deg'.split():
                assert r[k]==old[k],(k,r[k],old[k])
            same+=1
    assert same==len(baseline)
    for key,g in group(rows,'case rep load cmd prior us').items():
        assert len({r['sensor_config']for r in g})==1,key
    sets=group(rows,'variant case rep load us')
    for k,seq in group(rows,'tag').items():
        base=[r for r in seq if r['variant']=='long']
        for (var,),x in group(seq,'variant').items():
            for a,b in zip(x,base):
                assert a['obs_13_before']==b['obs_13_before'],(var,k)
                if float(a['obs_13_pulses_requested']):break
                assert a['obs_13_trajectory']==b['obs_13_trajectory']
    t=train(rows)
    stats=compare(t,baseline='long')
    for (var,),rs in group(rows,'variant').items():
        d=stats[var]
        d['acted_sequences']=len(set(z['tag'] for z in rs if float(z['obs_13_pulses_requested'])))
        d['active_commands']=sum(float(z['obs_13_pulses_requested'])>0 for z in rs)
        d['lost_or_wrong']=sum(any(int(z[k])for k in ('outside','below','wrong','foreign','uncommanded'))for z in rs)
        d['max_lift_N']=max(float(z['obs_13_up_N'])for z in rs)
        d['largest_z_mm']=max(float(z['obs_13_roller_high'])for z in rs)
        print(var,*(d[k]for k in ('total','first','passed','wins','losses','bounds','acted_sequences','lost_or_wrong','extra','warned')),d['stops'].get('guide',0),d['max_lift_N'])
    print('Original commands matched',same)
    return stats
if __name__=='__main__':
    res=measure(readrows(here/'timer_270101_1201.csv.gz'),here.parent/'tipping_270101_1132/rollers_270101_1135.csv.gz')
    with (here/'counts_270101_1206.json').open('x')as out:json.dump(res,out,indent=2)

