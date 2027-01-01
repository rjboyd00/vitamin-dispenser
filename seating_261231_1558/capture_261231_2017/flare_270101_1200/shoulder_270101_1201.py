"""Paired long-roller static shoulders. Keep named meshes, sorter, and drive unchanged."""
from rollers_270101_1135 import *
import csv,gzip
OUT=Path(__file__).resolve().parent
batch.ROOT=OUT
BASE=OUT.parent/'tipping_270101_1132/rollers_270101_1135.csv.gz'
with gzip.open(BASE,'rt') as f:
    REF={(r['tag'],int(r['cmd'])):r for r in csv.DictReader(f) if r['variant']=='long'}
def audit_mesh(doc,s):
    _,a=readmesh(doc,'guide_flare'+str(s))
    _,b=readmesh(doc,'guide_neck'+str(s))
    y0,y1,y2=min(a[:,1]),max(a[:,1]),max(b[:,1])
    assert abs(y1-min(b[:,1]))<.00001 and y0+4<y1<y2-4
    def extent(v,y,z):
        xs=s*v[np.isclose(v[:,1],y)&np.isclose(v[:,2],z),0]
        assert len(xs)==2 and np.ptp(xs)>.999 and max(xs)<17.00001
        return min(xs)
    points=[]
    for z in [0.,17.]:
        x0,x1,x2=extent(a,y0,z),extent(a,y1,z),extent(b,y2,z)
        assert x0==16 and x0>x1>x2 and abs(x1-extent(b,y1,z))<.00001
        assert abs(x1-x2-.8-z*.14)<.00001
        points.append((x0,x1,x2))
    assert points[0][2]==points[1][2]
    x0,x1,x2=points[0]
    prefix='left_'if s<0 else 'right_'
    return {prefix+k:round(float(v),6)for k,v in dict(knee_mm=y1-y0,run_mm=y2-y0,flare_deg=np.rad2deg(np.arctan2(x0-x1,y1-y0)),neck_deg=np.rad2deg(np.arctan2(x1-x2,y2-y1)),outlet_mm=2*x2).items()}
@dataclass(frozen=True)
class Shoulder(Roller):
    def geometry(self,doc):
        super().geometry(doc)
        for side in [-1,1]:
            for key in ['flare','neck']:
                g,v=readmesh(doc,'guide_'+key+str(side))
                y=max(v[:,1]) if key=='flare' else min(v[:,1])
                edge=np.isclose(v[:,1],y)&(v[:,2]>1)&(abs(v[:,0])<16.999)
                assert edge.sum()==(1 if key=='flare' else 2)
                v[edge,0]+=side*.14*v[edge,2]
                save(g,v)
            audit_mesh(doc,side)
    def simulate(self,q,l,stress):
        q.switch(1,1,1)
        q.validate()
        for n in ['guide_flare-1','guide_flare1','guide_neck-1','guide_neck1','roller']:
            g=q.model.geom(n)
            assert q.groups[g.id]==(14 if n=='roller' else 4)
            assert g.contype[0]==2 and g.conaffinity[0]==1,(n,g.contype,g.conaffinity)
        return super().simulate(q,l,stress)
arms=[Shoulder(**{**vars(rollers[0]),'name':name,'left':a,'right':b})
       for name,a,b in [('soft',.635,.635),('offset_knees',.415,.635)]]
def run_shoulder(job):
    out=[]
    for arm in arms:
        rows,ts,q=trial(arm,job)
        doc=ET.fromstring(q.xml)
        geo={**check(q),**audit_mesh(doc,-1),**audit_mesh(doc,1)}
        for row,(h,c,samp)in zip(rows,q.frames,strict=True):
            row.update(geo)
            row['sensor_config']=hashlib.sha256(c.tobytes()+samp.tobytes()).hexdigest()[:20]
            row['samples']=int((h[:,1,0]>=0).sum())
            row['hardware']=hashlib.sha256(c.tobytes()).hexdigest()[:20]
            row['valid_start']=1
            base=REF[row['tag'],1]
            assert str(row['pose'])==base['pose'] and str(row['unit'])==base['unit']
            if (row['tag'],int(row['cmd']))in REF:
                ctrl=REF[row['tag'],int(row['cmd'])]
                if int(row['prior'])==int(ctrl['prior']):assert row['sensor_config']==ctrl['sensor_config']
        out.extend(rows)
    return out
if __name__=='__main__':
    jobs=grid(125,[601,602,603])
    assert len(jobs)==132
    sweep('runs_270101_1201.csv.gz',run_shoulder,jobs,3)
