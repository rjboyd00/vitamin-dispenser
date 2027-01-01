"""Probe compiled surfaces, check drop paths, and pair the two-turn records with the fresh control."""
import csv,json,sys,collections,statistics,itertools
from pathlib import Path
from disk_261230_0139 import Disk,ROOT,datetime,np,mj,math

def geometry(c):
    d=Disk(c,1)
    d.m.geom_group[:]=np.where(d.m.geom_bodyid==1,1,np.where(d.m.geom_bodyid==0,0,2))
    ids=np.zeros(1,dtype=np.int32)
    def ray(x,y,z,v,group):
        groups=np.eye(6,dtype=np.uint8)[group]
        return mj.mj_ray(d.m,d.d,np.array([x,y,z],float),np.array(v,float),groups,True,-1,ids)
    down=(0,0,-1)
    e=c['ecc']
    def close(x,y):
        assert abs(x-y)<.0001,(c['name'],x,y)
    def pose(angle):
        d.d.qpos[0]=angle
        mj.mj_forward(d.m,d.d)
    pose(0.)
    close(ray(0,0,22.1,down,0),22.1-c['seat'])
    close(ray(0,2*e,22.1,down,0),22.1+52)
    for s in (-1,1):
        close(ray(0,0,23.0,(s,0,0),0),c['right'][0][0])
        close(ray(0,0,23.0,(0,s,0),0),c['lane']/2)
        close(ray(0,2*e,0,(s,0,0),0),c['exit_half'][0])
        close(ray(0,2*e,0,(0,s,0),0),c['exit_half'][1])
        for z in [15.5,18,20.5,21.99]:
            close(ray(0,0,z,(s,0,0),1),c['r']+c['lip']*max(0,z-c['flare_z'])/(22-c['flare_z']))
            close(ray(0,0,z,(0,s,0),1),c['span']/2)
    close(ray(0,2*e,22.1,down,1),.1)
    close(ray(0,0,22.1,down,1),-1)
    pose(math.pi/2)
    close(ray(e,e,22.1,down,1),-1)
    close(ray(0,0,22.1,down,1),.1)
    close(ray(0,2*e,22.1,down,1),.1)
    pose(math.pi)
    close(ray(0,2*e,22.1,down,1),-1)
    close(ray(0,0,22.1,down,1),.1)
    close(ray(0,0,c['seat']+.05,(0,0,1),1),c['deck_gap']-.05)
    return dict(hardware=c['drum'],name=c['name'],spindle_y=e,slot_span=c['span'],slot_width=round(c['r']*2,3),
                slot_mouth=round((c['r']+c['lip'])*2,3),floor=c['seat'],disk_thickness=round(22-c['seat']-c['deck_gap'],3),
                nominal_vertical_inertia=float(d.m.body('wheel').inertia[2]),compiled_rays=True)

def rows(path):
    return list(csv.DictReader(next(path.glob('cycles*csv')).open()))

def groups(rs,fields):
    d=collections.defaultdict(list)
    for r in rs:d[tuple(r[k] for k in fields)].append(r)
    return d

def ok(r):
    return bool(r['status']=='complete' and int(r['drops'])==1 and float(r['pinch_ms'])<10)

def summarize(rs):
    piles=groups(rs,['pill','seed'])
    runs={k:len(v)==2 and all(map(ok,v)) for k,v in piles.items()}
    return dict(piles=len(piles),first=sum(ok(r[0]) for r in piles.values()),two=sum(runs.values()),attempts=len(rs),
                clean=sum(map(ok,rs)),empty=sum(r['status']=='complete' and r['drops']=='0' for r in rs),
                stops=sum(r['status']!='complete' for r in rs),pinch=sum(float(r['pinch_ms'])>=10 for r in rs),
                multi=sum(int(r['drops'])>1 for r in rs),drops=sum(int(r['drops']) for r in rs),
                high=sum(int(r['wait_above']) for r in rs),max_overlap_mm=max(float(r['max_overlap_mm']) for r in rs)),runs

def main():
    folder=ROOT/sys.argv[1]
    cs=json.loads(next(folder.glob('config*.json')).read_text())['configs']
    probes=[]
    for name,size in sorted(set((c['name'],c['drum']) for c in cs)):
        probes.append(geometry(next(c for c in cs if c['drum']==size and c['name']==name)))
    print(probes,flush=True)
    if '--geometry' in sys.argv:return
    fresh=[r for r in rows(ROOT.parent/'results'/'fresh_261230_0137') if r['design']=='still.free' and int(r['turn'])<=2]
    starts={(r['pill'],r['seed']):r['start_signature'] for r in fresh if r['turn']=='1'}
    assert len(starts)==48
    data=rows(folder)
    drops=[]
    for r in data:
        assert r['start_signature']==starts[(r['pill'],r['seed'])]
        assert not r['warnings'] and not int(r['batch_limit_samples'])
        chute=json.loads(r['chute_txyz'])
        assert len(chute)==int(r['drops']) and set(chute)==set(r['exits'].split())
        for t,x,y,z in chute.values():
            assert abs(x)<=8.5 and abs(y-50)<=15.6 and -31<=z<=-29
            drops.append((x,y,z))
    assert len(groups(data,['design','pill','seed']))==96
    report={'hardware':probes,'paired_initial_states':96,'discharges_in_tunnel':len(drops),
       'maximum_deviation_from_outlet_center_mm':[max(abs(q[k]-origin) for q in drops) for k,origin in enumerate((0,50))]}
    detail=[]
    for pill in ['all',*sorted({r['pill'] for r in fresh})]:
        sub=[r for r in data+fresh if r['pill']==pill or pill=='all']
        base=summarize([r for r in sub if r['design']=='still.free'])[1]
        for (design,),rs in sorted(groups(sub,['design']).items()):
            counts,flags=summarize(rs)
            assert base.keys()==flags.keys()
            d=dict(pill=pill,design=design,**counts,gains=sum(v and not base[k] for k,v in flags.items()),
                   losses=sum(base[k] and not v for k,v in flags.items()))
            detail.append(d)
            if pill=='all':print(d)
    report['all']=detail[:3]
    tag=datetime.now().strftime('%y%m%d_%H%M')
    with (ROOT/f'checks_{tag}.json').open('x') as f:json.dump(report,f,indent=2)
    with (ROOT/f'paired_results_{tag}.csv').open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(detail[0]))
        w.writeheader()
        w.writerows(detail)
    print(tag)
if __name__=='__main__':main()
