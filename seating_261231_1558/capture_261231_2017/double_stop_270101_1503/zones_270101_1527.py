"""Compare six treated teeth with the reference and full-length treatments on identical starts."""
import summary_270101_1520 as study
from summary_270101_1520 import load,validate,save,paired,describe
from stepcheck_270101_1524 import match
study.STAMP='270101_1527'
def main():
    full=load('wing faces local',801,8)
    fine=load('thin localfine',267,6)
    subset=match(full,fine,267)
    fish=load('long localoil',135,7,us=31.25)
    small=load('large localoil',135,6,us=15.625)
    validate(dict(fish,**{'f_'+k:v for k,v in small.items()}),135,13)
    summary,oil,stats=[],[],[]
    for tag,group,unit,out,base in [('all',full,'model',summary,'sweepV75'),('first',subset,'model',summary,'sweepV75'),
                                     ('fine',fine,'model',summary,'sweepV75'),('long',fish,'seed',oil,'base'),
                                     ('long_fine',small,'seed',oil,'base')]:
        for a in ['six','six_wings']:
            describe(tag,{a:group[a]},out)
            for b in [base,'stair' if a=='six' else 'both']:
                if b in group:stats.extend(paired(tag,group,b,a,unit))
        stats.extend(paired(tag,group,'six','six_wings',unit))
    for row in summary+oil:
        if row['group']=='all':
            print(*(row.get(k,'')for k in 'panel design n single full double withheld approach pinch overlap any_peak_N_median any_peak_N_p95 any_peak_N_max any_slip_mJ_median'.split()))
    assert sum(t['n']for t in summary+oil if t['group']=='all'and t['panel']!='first')==2676
    save('zone_cycles',summary)
    save('zone_inlet',oil)
    save('zone_changes',stats)
if __name__=='__main__':main()
