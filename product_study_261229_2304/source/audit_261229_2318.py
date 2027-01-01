"""Locate the misleading second 'exit' in an early unsealed run. Then test the closed path."""
from batch_261229_2305 import CheckedTrial,CheckedBottle,ROOT,np,json,datetime,model
from shared_rounds_261229_2314 import group
from control_261229_2307 import GravityControl,DATA,MODES
from refine_261229_2309 import bare
from pair_261229_2308 import prepared
from pathlib import Path
import csv

def incident():
    c=group('adderall')[0]
    start=CheckedBottle(dict(c,step=.00025)).pack(2804)
    sim=CheckedTrial(c,start,2804,True)
    rows=sim.run(2)
    archive=next((ROOT/'results').glob('rounds_*/cycles_*.csv'))
    original=[r for r in csv.DictReader(archive.open()) if r['design']=='dedicated' and r['seed']=='2804' and r['pill']=='adderall']
    assert len(original)==len(rows)==2 and all(a['exits']==b['exits'] and a['pause_signature']==b['pause_signature'] for a,b in zip(original,rows))
    t,ang,x,rot=map(np.array,zip(*sim.frames))
    log=[]
    for item in map(int,rows[1]['exits'].split()):
        j=np.flatnonzero(x[:,item,2]<-32)[0]
        pos=x[j,item]
        log.append(dict(id=item,time=round(t[j],6),xyz=pos.round(4).tolist(),outside_housing=bool(abs(pos[0])>31)))
    assert sum(r['outside_housing'] for r in log)==1
    return log

def checks():
    configs=[dict(model(p,v),initial=0,shake=0,sealed=True) for p in DATA for v in MODES]
    configs+=[dict(bare(p),initial=0,shake=0,sealed=True) for p in DATA]
    configs+=[dict(c,initial=0,shake=0,sealed=True) for c in group('far5')[2:]]
    rows=[]
    for c in configs:
        # The no-guide B drum and both cross-size cases use the edge posture.
        sim=GravityControl(dict(c,name='edge' if c['name'] in ('bare','covers9','all9') else c['name']))
        r=sim.check()
        r['mode']=c['name']
        r['chute']={str(k):v for k,v in sim.chute.items()}
        rows.append(r)
        assert r['status']=='complete' and r['drops']==1 and len(sim.chute)==len(r['crossings_s'])==1
        assert r['pinch_ms']<10 and not r['samples_at_cap']
    return rows

if __name__=='__main__':
    old=incident()
    print('unsealed incident',old,flush=True)
    examples=json.loads(next((ROOT/'checks').glob('containment_*json')).read_text())
    pairs=[prepared(e['pill'],sealed=True) for e in examples]
    assert all(r['drops']==2 and len(json.loads(r['chute_txyz']))==2 and r['status']=='complete' for r in pairs)
    controls=checks()
    path=ROOT/'checks'/datetime.now().strftime('outlet_audit_%y%m%d_%H%M.json')
    content=json.dumps(dict(unsealed_incident=old,closed_pairs=pairs,closed_controls=controls),indent=2)
    with path.open('x') as f:f.write(content)
    print(path,len(controls),len(pairs))
