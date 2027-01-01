"""Localized stationary lead-out relief and lowered insert-floor controls at matched starts."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
K=ROOT.parent/'clutch_270101_1243'
sys.path.insert(0,str(K))
from holdout_270101_1300 import *
from trace_270101_1212 import mesh
import xml.etree.ElementTree as ET
arms={'stock':(0,0,0),'chamfer':(.9,0,0),'back04':(.4,.4,0),'back08':(.8,.8,0),'floor25':(0,0,.25),'floor50':(0,0,.50)}
def fixture_arm(i,load,r,us,name):
    s=fixture(i,load,r,us,Long)
    a,b,c=arms[name]
    if name=='stock':return s
    tree=ET.fromstring(s.xml)
    if a:
        m=s.model
        g=m.geom(74);ref=m.mesh(int(g.dataid[0])).name
        shape=tree.find(f"./asset/mesh[@name='{ref}']")
        v=np.fromstring(shape.attrib['vertex'],sep=' ').reshape(-1,3)
        assert abs(v[:,0].min()-4.875)<1e-5 and abs(v[:,0].max()-31)<1e-5
        v[v[:,0]<5,0]+=a
        shape.set('vertex',' '.join(map(str,v.ravel())))
        if b:
            fixed=tree.find('worldbody').findall('geom')
            for j in (50,53):
                g=fixed[j]
                p=np.fromstring(g.attrib['pos'],sep=' ')
                h=np.fromstring(g.attrib['size'],sep=' ')
                assert abs(p[0]-h[0]-4.875)<1e-6
                p[0]+=b/2;h[0]-=b/2
                g.set('pos',' '.join(map(str,p)));g.set('size',' '.join(map(str,h)))
    if c:
        m=s.model
        g=m.geom(151);ref=m.mesh(int(g.dataid[0])).name
        shape=tree.find(f"./asset/mesh[@name='{ref}']")
        v=np.fromstring(shape.attrib['vertex'],sep=' ').reshape(-1,3)
        assert abs(v[:,2].max()-s.pocket[2])<1e-5
        v[v[:,2]>15,2]-=c
        shape.set('vertex',' '.join(map(str,v.ravel())))
        s.pocket=(*s.pocket[:2],s.pocket[2]-c)
    s.xml=ET.tostring(tree,encoding='unicode')
    s.model=mj.MjModel.from_xml_string(s.xml)
    s.data=mj.MjData(s.model)
    for j,goal in ((74,4.875+a),(50,4.875+b),(53,4.875+b)):assert abs(mesh(s.model,j)[:,0].min()-goal)<1e-5
    assert abs(mesh(s.model,151)[:,2].max()-s.pocket[2])<1e-5
    return s
def run_one(job):
    q,us,name=job;i=int(q['case']);r=int(q['rep']);l=q['load']
    s=fixture_arm(i,l,r,us,name);tr=Inspect(s,i,l,r,us,1,q['offset'])
    row=tr.inspect(debounce);x,st,ev,status=tr.arrays
    assert row['pose']==q['pose'] and row['seed']==int(q['seed'])
    if name=='stock' and us==float(q['us']):
        for k in ('prefix','outcome','opposing_ms','max_overlap_mm','strict_broad','turn','lower'):assert str(row[k])==str(q[k]),(i,k,row[k],q[k])
    i0=s.model.joint('drum').qposadr[0]
    turn=row['turn']
    v=x[:,i0];deck=x[:,-7*s.n:].reshape(-1,s.n,7)
    heights=[];protrudes=[]
    if turn>=0:
        for j,p in enumerate(deck[turn]):
            t=s.vs[j]@rotation(p[3:]).T+p[:3]
            if t[:,1].max()>-12.375 and t[:,1].min()<s.face and t[:,2].min()<=22:
                heights.append(t[:,2].max());protrudes.append(np.linalg.norm(t[:,[0,2]],axis=1).max()-22)
    row.update(variant=name,source=q['panel'],source_step=q['us'],end_deg=round(math.degrees(v[-1]),3),
            peak_angle_deg=round(math.degrees(v.max()),3),turn_height=round(max(heights),4)if heights else '',
            radial_excess=round(max(protrudes),4)if protrudes else '',turn_contenders=len(heights))
    return row
def archived():
    rows=[]
    for panel,offset,filename in [('screen',90000000,'shared_270101_1256.csv.gz'),('holdout',100000000,'holdout_270101_1300.csv.gz')]:
        for q in csv.DictReader(gzip.open(K/filename,'rt')):
            if q['hardware']=='Long':rows.append(dict(q,panel=panel,offset=offset))
    return rows
def run(jobs,filename):
    with ThreadPoolExecutor(3)as pool,open(ROOT/filename,'x') as out:
        writer=None
        for j,r in enumerate(pool.map(run_one,jobs)):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(r));writer.writeheader()
            writer.writerow(r);out.flush()
            if j<24 or j%20==0:print(j,r['case'],r['us'],r['variant'],r['outcome'],r['opposing_ms'],r['end_deg'],r['turn_height'],r['radial_excess'],flush=True)
if __name__=='__main__':
    cases=[q for q in archived() if q['pinch_flag']=='True' and float(q['opposing_ms'])>500]
    assert len(cases)==2
    run([(q,us,name)for q in cases for us in (62.5,31.25)for name in arms],'stalls_270101_1315.csv')
