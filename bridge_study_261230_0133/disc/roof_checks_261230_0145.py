"""Verify the covered trough, stationary plate, and matched starting piles against both controls."""
from covered_261230_0144 import *
from checks_261230_0141 import rows,groups,summarize

def inspect(c):
    model=Covered(c,1)
    m,d=model.m,model.d
    m.geom_group[:]=np.where(m.geom_bodyid==0,0,np.where(m.geom_bodyid==1,1,2))
    mj.mj_forward(m,d)
    h=c['lane']/2
    w=c['right'][0][0]
    n=0
    def probe(x,y,z,vec,distance,group=0):
        nonlocal n
        actual=mj.mj_ray(m,d,np.array([x,y,z],float),np.array(vec,float),np.eye(6,dtype=np.uint8)[group],True,-1,None)
        assert abs(distance-actual)<.0001,(x,y,z,vec,distance,actual)
        n+=1
    down,up=(0,0,-1),(0,0,1)
    probe(0,-58,130,up,14)
    for x,y in [(0,-58),(12,-58),(-12,-58),(0,-43),(0,-40.5)]:
        z=29+(-y-h)*.55+max(0,abs(x)-.2)
        probe(x,y,80,down,80-z)
    for y in (-39.5,-34,-31,-27,-16,-h-.1):
        floor=29+(-y-h)*.55
        rise=13.5+max(0,-y-30)*.75
        for x in (0,2,-2,7,-7,12,-12):
            bed=floor+max(0,abs(x)-.2)
            top=floor+rise
            probe(x,y,(top+bed)/2,down,(top-bed)/2)
            probe(x,y,(top+bed)/2,up,(top-bed)/2)
    # Sample the flat cover lower surface across the swept disk. Skip the feed aperture.
    for x in np.arange(-41.75,42,1.5):
        for y in np.arange(-16.75,67,1.5):
            if math.hypot(x,y-25)>42 or (abs(x)<=w+.0001 and abs(y)<=h+.0001):continue
            probe(x,y,22.25,up,.25)
    for s in (-1,1):
        probe(0,0,26,(s,0,0),w)
        probe(0,0,26,(0,s,0),h)
        probe(0,50,0,(s,0,0),8.5)
        probe(0,50,0,(0,s,0),15.6)
    probe(0,0,22.1,down,22.1-c['seat'])
    probe(0,50,22.1,down,22.1+52)
    for angle,x,y in [(0,0,0),(math.pi/2,25,25),(math.pi,0,50)]:
        d.qpos[0]=angle
        mj.mj_forward(m,d)
        probe(x,y,22.1,down,-1,1)
        probe(-x,50-y,22.1,down,.1,1)
        probe(-x,50-y,c['seat']+.05,up,.30,1)
    return n

def main():
    report=dict(rays={p:inspect(case(p)) for p in ('BA1','size00')})
    print(report)
    if len(sys.argv)<2:return
    folder=ROOT/sys.argv[1]
    fresh=[r for r in rows(ROOT.parent/'results'/'fresh_261230_0137') if r['design']=='still.free' and int(r['turn'])<=2 and int(r['seed'])<=7104]
    direct=[r for r in rows(ROOT/'run_261230_0143') if r['design']=='disk.flare' and int(r['seed'])<=7104]
    rail=[r for r in rows(ROOT.parent/'results'/'rail_261230_0142') if r['design']=='roof']
    data=rows(folder)
    key=lambda r:(r['pill'],r['seed'])
    starts={key(r):r['start_signature'] for r in fresh if r['turn']=='1'}
    assert len(starts)==24
    for control in (fresh,direct,rail,data):
        assert {key(r):r['start_signature'] for r in control if r['turn']=='1'}==starts
    assert not any(r['warnings'] or int(r['batch_limit_samples']) for r in data)
    for r in data:
        paths=json.loads(r['chute_txyz'])
        assert set(r['exits'].split())==set(paths.keys()) and len(paths)==int(r['drops'])
        for t,x,y,z in paths.values():
            assert abs(x)<=8.5 and abs(y-50)<=15.6 and -31<=z<=-29
    report['matched_starts']=24
    detail=[]
    for p in ['all',*FRESH]:
        for design,rs in groups([r for r in fresh+direct+rail+data if p=='all' or p==r['pill']],['design']).items():
            summary,flags=summarize(rs)
            item=dict(pill=p,design=design[0],**summary)
            for k in ('entries','lined'):
                item[k]=sum(int(r[k]) for r in rs) if k in rs[0] else ''
            for k,cs in [('direct',direct),('roof',rail)]:
                ctrl=summarize([r for r in cs if p=='all' or p==r['pill']])[1]
                item[k+'_gains']=sum(v and not ctrl[i] for i,v in flags.items())
                item[k+'_losses']=sum(not v and ctrl[i] for i,v in flags.items())
            if p=='all':print(item)
            detail.append(item)
    report['all']=detail[:4]
    tag=datetime.now().strftime('%y%m%d_%H%M')
    with (ROOT/f'roof_checks_{tag}.json').open('x') as f:json.dump(report,f,indent=2)
    with (ROOT/f'roof_results_{tag}.csv').open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(detail[0]))
        w.writeheader()
        w.writerows(detail)
    print(tag)
if __name__=='__main__':main()
