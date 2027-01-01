"""Matched step-size sensitivity. Keep previously replayed cases once per comparison."""
from summary_270101_1520 import load, validate, paired, describe, save
def match(source, fine, expected):
    panel={a:{k:source[a][k]for k in rows}for a,rows in fine.items()}
    validate(dict(panel,**{'new_'+a:rows for a,rows in fine.items()}),expected,2*len(fine))
    return panel
def main():
    large=load('large',135,4)
    prev=load('repeat',11,7,us=15.625)
    long=match(load('long spring',135,7),large,135)
    # These were deliberately rerun as part of the full panel. Check all recorded fields.
    for a,rg in large.items():
        for k,r in prev[a].items():
            assert r==rg[k],(a,k)
    thin=load('thin',267,4)
    short=match(load('wing faces',801,6),thin,267)
    cycles,oil,ci=[],[],[]
    for tag,p in [('first',short),('finer',thin)]:
        describe(tag,p,cycles)
        for a,b in [('sweepV75','stair'),('sweepV75','both'),('stair','friction')]:
            ci.extend(paired(tag,p,a,b,'model'))
    for tag,p in [('long',long),('long_finer',large)]:
        describe(tag,p,oil)
        for a,b in [('base','both'),('base_spring','both_spring')]:
            ci.extend(paired(tag,p,a,b,'seed'))
    for row in cycles+oil:
        if row['group']=='all':
            print(*(row.get(k,'')for k in 'panel design n single full double approach pinch overlap any_peak_N_median any_peak_N_p95 any_peak_N_max any_slip_mJ_median'.split()))
    assert sum(len(d) for p in (large,thin)for d in p.values())==1608
    save('checks_cycle',cycles)
    save('checks_long',oil)
    save('checks_paired',ci)
if __name__=='__main__':main()
