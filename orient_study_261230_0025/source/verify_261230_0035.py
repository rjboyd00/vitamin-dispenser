"""Check reference-frame controls and four dynamic reruns from the archived poses."""
from motion_261230_0027 import *
from trial_261229_2305 import orientations
from loading_261230_0027 import datetime
from confirm_261230_0031 import LipTrial
def verify():
    test=[]
    for a in range(0,360,90):
        c=design('BE1','track','cradle','YZ')
        s=Carriage(c,1)
        s.d.qpos[:3]=[.2,-.2,math.radians(a)]
        mj.mj_forward(s.m,s.d)
        assert np.allclose(s.d.xpos[1],[0,.2,-.2])
        test.append(dict(angle=a,x=s.d.xpos[1].tolist()))
    for angle in [0,10,15,45,90]:
        # Rotate local Z toward the shaft and recover the known angle in degrees.
        t=math.radians(angle-90)/2
        q=[math.cos(t),math.sin(t),0,0]
        s.q[0,3:]=q
        recovered=Guided.axis(type('Probe',(),{'s':s})(),0)
        assert recovered==angle,(angle,recovered)
    match=[]
    for tag,name,p,i in [('screen','direct.standard.fixed','BE1',6101),('matches','track.standard.fixed','BG1',6201),
                         ('compare','track.cradle.YZ','size00',6205),('confirm','nominal_wide','BJ1',6403)]:
        folder,=(ROOT/'results').glob(tag+'_*')
        cfg=json.loads(next(folder.glob('config*.json')).read_text())
        c=next(a for a in cfg['configs'] if (a['name'],a['pill'])==(name,p))
        seq=one((c,i,cfg['turns'],LipTrial if tag=='confirm' else Oscillation))
        archive=[r for r in get(tag) if (r['design'],r['pill'],r['seed'])==(name,p,str(i))]
        assert [{k:str(v) for k,v in row.items()} for row in seq]==archive,(tag,name)
        match.append(dict(batch=tag,design=name,pill=p,seed=i,turns=len(seq),fields=len(seq[0])))
    return dict(center_at_degrees=test,angles_checked=[0,10,15,45,90],reruns=match)
if __name__=='__main__':
    result=verify()
    p=ROOT/'checks'/datetime.now().strftime('reruns_%y%m%d_%H%M.json')
    with p.open('x') as h:json.dump(result,h,indent=2)
    print(p,result)
