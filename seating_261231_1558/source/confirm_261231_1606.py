"""Holdout choices read the development screen only. Selection is fixed before holdout analysis."""
from spring_261231_1604 import *
from scorecards_261231_1606 import batch_rows,split,total
CONTROL=['stock','stock_spring']
def advance():
    report={k:total(g) for k,g in split(batch_rows('springs',DEVELOP,SPRINGS,12.5)).items()}
    def rank(k):
        a=report[k]
        return -a['passed'],a['stalled'],a['warning'],-a['raw'],k
    best=min([n for n in SPRINGS if n!='stock_spring'],key=rank)
    return [best.removesuffix('_spring'),best]
def schedule(mode,workers):
    setup()
    if mode=='control':
        run_many(mode,CONTROL,HOLDOUT,workers=workers)
    if mode=='confirm':
        candidate=advance()
        print('Selected using development only',candidate)
        with (ROOT/'analysis'/f'selection_{stamp()}.json').open('x') as f:
            json.dump(dict(control=CONTROL,candidate=candidate,profiles=Counter(p['pill']for p in HOLDOUT),
                counts={k:total(g)for k,g in split(batch_rows('springs',DEVELOP,SPRINGS,12.5)).items()}),f,indent=2)
        run_many(mode,candidate,HOLDOUT,workers=workers)
    if mode=='finer':
        assert set(Counter(p['pill']for p in HOLDOUT[:24]).values())=={4}
        run_many(mode,CONTROL+advance(),HOLDOUT[:24],us=5,workers=workers)
if __name__=='__main__':schedule(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 12)
