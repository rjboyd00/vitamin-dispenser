"""Test a canted roller in the wider part of the entry. Length is limited for small shafts."""
from triangles_270101_0203 import *
import time
OUT=Path(__file__).resolve().parent
batch.ROOT=OUT
@dataclass(frozen=True)
class Roller(Cassette):
    shift:float=0.
    long:bool=True
    nose_gap:float=.55
    def geometry(self,doc):
        super().geometry(doc)
        b=doc.find(".//body[@name='orienter']")
        obj=b.find('geom');r=float(obj.get("size"))
        p=val(b,'pos')+val(obj,'fromto').reshape(2,3)
        w=min(abs(readmesh(doc,'guide_neck1')[1][:,0]))
        D=-min(readmesh(doc,'guide_flare1')[1][:,1])
        shoe=doc.find(".//geom[@name='shoe']")
        h=val(shoe,'pos')[2]-val(shoe,'size')[2]-.40
        z=h+r+.075+self.nose_gap
        if self.long:
            # Entry at least 2 mm beyond fixed seam. Do not lengthen the roller beyond 22 mm.
            p[0,1]=max(-D+2.0+r,p[1,1]-22.)
        p[1,2]=z
        p[0,2]=max(p[0,2],z+.5)
        p[:,0]=self.shift*max(0,min(1.8,w-r-.46))
        span=p[1]-p[0];axis=span/np.linalg.norm(span)
        assert w-r-abs(p[0,0])>=.37 and min(p[:,1])-r+D>=1.99 and z-.075-r>h+.30
        b.set('pos',vec(p.mean(axis=0)))
        obj.set("fromto",vec(np.r_[-span/2,span/2]))
        b.findall('joint')[1].set("axis",vec(axis))
def wheel12(name,**kw):return Roller(**{**vars(control),'name':name,**kw})
rollers=[wheel12("long"),wheel12("offset",shift=.85),wheel12("continuous",shift=.85,cycle=0),wheel12("reverse",shift=.85,cycle=3)]
def check(q):
    doc=ET.fromstring(q.xml)
    b=doc.find(".//body[@name='orienter']")
    obj=b.find('geom');r=float(obj.get("size"))
    ends=val(b,'pos')+val(obj,'fromto').reshape(2,3)
    shoe=doc.find(".//geom[@name='shoe']")
    pad=val(shoe,'pos')[1]-val(shoe,'size')[1]-q.stroke
    assert np.allclose(q.model.geom("roller").size[0],r)
    assert q.groups[q.model.geom("roller").id]==14
    assert np.all(q.groups[-q.n:]==11)
    gaps=[q.D+ends[:,1].min()-r,pad-ends[:,1].max()-r,q.pocket.W/2-abs(ends[0,0])-r,ends[:,2].min()-r-.075-q.pocket.nom_h]
    assert min(gaps)>.30,(q.c,gaps)
    return dict(seam=round(gaps[0],5),pad=round(gaps[1],5),wall=round(gaps[2],5),head=round(gaps[3],5))
def evaluate(job,arms):
    out=[]
    for arm in arms:
        rows,ts,q=trial(arm,job)
        margin=check(q)
        for row,(h,c,samp) in zip(rows,q.frames,strict=True):
            row.update(margin)
            row['sensor_config']=hashlib.sha256(c.tobytes()+samp.tobytes()).hexdigest()[:20]
            row['samples']=int((h[:,1,0]>=0).sum())
        out.extend(rows)
    assert len({r['pose']for r in out})==len({r['unit']for r in out})==1
    return out
def one(job):return evaluate(job,rollers)
if __name__=='__main__':sweep('rollers_270101_1135.csv.gz',one,grid(125,[601,602,603]),5)

