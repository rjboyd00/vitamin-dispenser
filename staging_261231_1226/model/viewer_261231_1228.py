"""Build a self-contained A/B viewer from the contact model's actual convex parts."""
from pathlib import Path
import argparse, datetime, importlib, json, sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'source'))
sys.dont_write_bytecode = True


def mesh(vertices, kind, group=0):
    p = np.unique(np.array(vertices, dtype=float), axis=0)
    hull = ConvexHull(p)
    tri = hull.simplices.copy()
    a, b, c = p[tri].transpose(1,0,2)
    flip = (np.cross(b-a,c-a) * hull.equations[:,:3]).sum(1) < 0
    tri[flip] = tri[flip,::-1]
    assert abs(np.einsum('ij,ij->',p[tri[:,0]],np.cross(p[tri[:,1]],p[tri[:,2]]))/6-hull.volume) < max(1e-5,hull.volume*1e-6)
    return dict(k=kind, g=group, p=p.round(6).ravel().tolist(), f=tri.ravel().tolist())


def geometry(arm, engine):
    parts = []
    for o in engine.shape(arm,'H24'):
        role, v = o['role'], np.array(o['vertices'],float)
        if role=='catch_floor':
            continue
        if role=='bottle_wall':
            # The solver extends these vertical panels far above its lid.
            v[:,2] = np.minimum(v[:,2],144)
        if o['id'] >= 130:
            kind = 'drive' if o['move'] else 'stage'
        elif o['rotor']:
            kind = 'end' if 'disc' in role else 'cradle' if role=='cradle' else 'pocket'
        elif role=='capped_v': kind = 'left' if o['move']==1 else 'right'
        elif role in ('neck', 'bottle_shoulder', 'bottle_wall'): kind='bottle'
        elif role in ('neck_land','shoulder_seal'): kind='lip'
        elif role=='exit' or role=='lip_bridge': kind='ramp'
        elif role.startswith('exit_bank_') or role=='outrigger': kind='bank'
        elif role=='safety_bed': kind='bed'
        elif role in ('rear_wall','rail_left','rail_right'): kind='guide'
        else: kind='body'
        assert int(o['move']) in (0,1,2,3), o
        parts.append(mesh(v,kind,4 if o['rotor'] else int(o['move'])))
    return parts


def capsule(pack):
    r=pack['diameter']/2
    h=pack['length']/2-r
    xyz=[]
    for end in (-1,1):
        for lat in np.linspace(0,np.pi/2,5):
            for lon in np.arange(12)*np.pi/6:
                xyz.append([r*np.cos(lat)*np.cos(lon),r*np.cos(lat)*np.sin(lon),end*(h+r*np.sin(lat))])
    return mesh(np.round(xyz,7),'blank')


def payload(engine,extras):
    q = np.array(engine.NEW[0]['q'])
    assert len(q)==16
    radius = engine.NEW[0]['diameter']/2
    blank=capsule(engine.NEW[0])
    saved = []
    order=np.argsort(q[:,2])
    for index in order:
        a=q[index]
        xyz=Rotation.from_quat(a[[4,5,6,3]]).apply(np.reshape(blank['p'],(-1,3)))+a[:3]
        saved.append(xyz.round(5).ravel().tolist())
    shape_id = engine.NEW[0]['pill']
    data=dict(blanks=dict(name=shape_id,seed=engine.NEW[0]['seed'],p=saved,f=blank['f'],diameter=2*radius,length=engine.NEW[0]['length']),models=[])
    descriptors=[
       (engine.WIDE,'Wide neck · circular drive','30 mm neck with flush lower ledges. Both rails move together.','48 / 72','13 fills with pressure warnings',16),
       (engine.CAND,'Light load · inclined drive','Seven capsules placed at the start. No device held back a larger pile.','55 / 72','12 fills with a drum stall',7),
       *extras]
    for name,title,note,result,risk,count in descriptors:
        c=engine.cases[name]
        g=geometry(name,engine)
        assert c.phase==1 and c.delay in (0,1115), c
        land = [p for p in g if p['k']=='lip']
        lower = [np.reshape(p['p'],(-1,3))[:,1] for p in land if np.ptp(np.reshape(p['p'],(-1,3))[:,1])<10]
        opening = round(max(l.min() for l in lower)-min(l.max() for l in lower),3) if len(lower)==2 else None
        if opening is not None:
            neck=next(o for o in engine.shape(name,'H24') if o['id']==0)
            opening=round(min(opening,2*min(x for x,y,z in neck['vertices'] if abs(z-88)<1e-4)),3)
        if name in (engine.WIDE,engine.CAND):
            assert opening==(30 if name==engine.WIDE else 23.8)
        data['models'].append(dict(id=name,title=title,note=note,result=result,risk=risk,count=count,g=g,open=opening,
            hz=c.hz,ry=c.ry,rz=c.rz,beta=max(0,c.delay-1000),rise=c.rise,teeth=c.teeth,step=c.relief,
            lever=c.lift,trigger=c.push,stage=any(o['k'] in ('stage','drive') for o in g)))
    return data


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--module',default='port_261231_0112')
    parser.add_argument('--extra',type=Path,help='JSON array of [arm,title,note,result,risk,displayed_start_count]')
    parser.add_argument('--draft',action='store_true')
    args=parser.parse_args()
    src=importlib.import_module(args.module)
    extra=json.loads(args.extra.read_text()) if args.extra else []
    data=payload(src,extra)
    packed=json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    html=(HERE/'layout_261231_1228.html').read_text().replace('/*CORE*/',(HERE/'render_261231_1228.js').read_text()).replace('/*DATA*/',packed)
    stamp=datetime.datetime.now().strftime('%y%m%d_%H%M')
    dest=HERE/('preview_261231_1228.html' if args.draft else f'dispenser_viewer_{stamp}.html')
    with dest.open('w' if args.draft else 'x') as f:f.write(html)
    print(dest,dest.stat().st_size,[(m['id'],len(m['g']),m['open']) for m in data['models']])
if __name__=='__main__':main()
