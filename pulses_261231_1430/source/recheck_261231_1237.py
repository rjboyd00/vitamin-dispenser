"""Cross-check six runs in an extracted copy. The default rebuilds only the validation solver."""
import argparse
from families_261231_1232 import *
def verify_examples():
    n=0
    for arm,tag in [(CAND,'verify'),(WIDE,'outlet'),(SENSE,'held'),(SLIM,'extras'),(CAM,'held'),(SIDE,'extras')]:
        ref=tag in ('verify','outlet')
        pack=(NEW if ref else VALID)[0]
        if ref:
            old=list(csv.DictReader(next((ROOT/'check').glob(tag+'_prior*csv')).open()))
        else:old=[q for q in records(tag) if q['design']==arm and q['signature']==pack['signature']]
        assert old
        trial=run((arm,pack,OFF,12.5,5 if ref else 8))
        assert len(trial)==len(old)
        for t,u in zip(trial,old):
            diff=[key for key in u if str(t[key])!=u[key]]
            assert not diff,(arm,t['turn'],diff)
            n+=1
        print(arm,len(old),'matched',flush=True)
    print(n,'rows reproduced')
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--skip-build',action='store_true')
    if not args.parse_args().skip_build:rebuild()
    verify_examples()
