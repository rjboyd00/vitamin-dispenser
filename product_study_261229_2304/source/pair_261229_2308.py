"""Deliberate two-body counterexamples under gravity only, starting at the load angle."""
from batch_261229_2305 import ROOT,model,CheckedTrial,np,json,datetime,mj
def prepared(pill,sealed=False):
    cfg=model(pill,'common',shake=0,initial=0.,sealed=sealed)
    half=cfg['length']/2+.1
    # Both pill centers start where the centerline of the large gel would lie.
    start=np.array([[0,y,cfg['seat']+8.5/2+.08,2**-.5,-2**-.5,0,0] for y in [-half,half]])
    t=CheckedTrial(cfg,start,0,True)
    assert t.d.ncon==0
    r,=t.run(1)
    return r
if __name__=='__main__':
    source=sorted((ROOT/'checks').glob('containment_*json'))[0]
    cases=[prepared(e['pill']) for e in json.loads(source.read_text())]
    dest=ROOT/'checks'/datetime.now().strftime('paired_fit_%y%m%d_%H%M.json')
    with dest.open('x') as f:json.dump(cases,f,indent=2)
    print([(r['pill'],r['drops'],r['status'],r['pinch_ms']) for r in cases])
