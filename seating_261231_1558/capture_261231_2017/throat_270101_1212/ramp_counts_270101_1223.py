"""Compare new guides with matched shelf branch. Keep carryover errors in the trial ledger."""
from totals_270101_1221 import *
def main():
    ramps=read('brow_270101_1223.csv.gz')
    old=[r for r in read('insert_625_*gz')+read('check_625_*gz')if r['arm']=='shelf']
    assert len(ramps)==1068 and len(old)==356
    out=[]
    for (load,),g in group(ramps+old,'load').items():
        for target in ['panel','2074','9013']:
            if target!='panel' and load=='solo':continue
            sel=[r for r in g if (int(r['rep'])<4 if target=='panel' else int(r['rep'])>=4 and r['case']==target)]
            for (k,),runs in group(sel,'arm').items():
                info=dict(load=load,target=target,arm=k,**stats(runs))
                info['approach']=sum(r['approach']=='True' for r in runs)
                info['transfer_failure']=sum(r['outcome']=='transfer' for r in runs)
                if k!='shelf':
                    pairs=paired([r for r in sel if r['arm']in ('shelf',k)],'shelf',k)
                    info.update(shared_valid=pairs['resolved_both'],shared_stall_prior=pairs['stall_a'],shared_stall_guide=pairs['stall_b'])
                else:info.update(shared_valid='',shared_stall_prior='',shared_stall_guide='')
                out.append(info)
    write(out,'ramp_counts_270101_1223.csv')
if __name__=='__main__':main()
