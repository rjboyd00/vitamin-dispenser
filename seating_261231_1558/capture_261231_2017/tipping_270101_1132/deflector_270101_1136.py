"""Fixed guide using the full space previously reserved for the roller."""
from rollers_270101_1135 import *
def vertices(q,hand):
    w=q.pocket.W;h=q.pocket.nom_h
    y0=1.20-q.D;y1=-.8-.54*q.pocket.nom_l-q.stroke-1.
    assert y1>y0+3.
    # One 1.5 mm plate, rising on approach. Edge sweeps from one side across the center.
    a=16.25
    z1=h+.70;z0=max(w+.40,z1+1.)
    if abs(hand)==1:
        section=[(a,y0,z0),(a,y1,z1),(-w*.30,y1,z1),(w*.45,y0,z0)]
    else:
        section=[(s*a,y,z)for s in (1,-1)for y,z in [(y0,z0),(y1,z1)]]
    return np.array([(np.sign(hand)*x,y,z+dz)for x,y,z in section for dz in (0.,1.50)])
@dataclass(frozen=True)
class Fixed(Cassette):
    hand:int=0
    def apply(self,q):
        q=super().apply(q)
        if self.hand:
            doc=ET.fromstring(q.xml);body=doc.find(".//body[@name='cassette']")
            v=vertices(q,self.hand)
            save(ET.SubElement(doc.find('asset'),'mesh',name='visor12'),v)
            ET.SubElement(body,'geom',name='visor12',type='mesh',mesh='visor12')
            q.xml=ET.tostring(doc,encoding='unicode');q.add()
            i=q.model.geom('visor12').id
            assert q.groups[i]==4 and q.model.geom_contype[i]==2 and q.model.geom_conaffinity[i]==1
            assert v[:,2].min()>q.pocket.nom_h+.69
            assert v[:,1].min()+q.D>1.19 and v[:,1].max()<-.8-.54*q.pocket.nom_l-q.stroke-.99
        # Keep six-degree bookkeeping and joint indices identical while removing roller contact.
        q.collision[-1]=(0,0)
        q.switch()
        return q
    def simulate(self,q,l,stress):
        out=super().simulate(q,l,stress)
        g=q.model.geom('roller')
        assert g.contype[0]==g.conaffinity[0]==0
        assert all(r['roller_N']==0 for r in out[0])
        return out
def fixed(name,hand):return Fixed(**{**vars(control),'name':name},hand=hand)
passive=[fixed('bare',0),fixed('right',1),fixed('left',-1),fixed('roof',2)]
def branch(job):return evaluate(job,passive)
if __name__=='__main__':sweep('passive_270101_1136.csv.gz',branch,grid(125,[601,602,603]),4)

