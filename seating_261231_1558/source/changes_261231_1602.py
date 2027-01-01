"""Matched 4 x 2 screen on the quarter-offset eight-tooth rail. Positions in millimeters."""
from trials_261231_1602 import *
from channel_261230_1533 import piece,plate
from transition_261231_0018 import Entry
from collections import Counter

DEVELOP=json.loads(next((ROOT/'input').glob('development_2*.json')).read_text())['packs']
HOLDOUT=json.loads(next((ROOT/'input').glob('holdback_2*.json')).read_text())['packs']
assert len({p['seed']for p in DEVELOP+HOLDOUT})==288
assert len(DEVELOP)==48 and len(HOLDOUT)==240
@dataclass(frozen=True)
class Transfer:
    name:str
    # Relative relief from the 6 mm rise datum at the entrance and exit of each of the two treads.
    ends:tuple
    drop:float
    flat:float
    bank:float
    roof:float
    stroke:float=0
    def label(self):return self.name+('_fork' if self.stroke else '')
    def geometry(self):
        original=shape(QUARTER,'H24')
        if self.name=='stock':items=original
        else:
            trans=Entry(boost=1.5,drop=self.drop,bank=self.bank,flat=self.flat)
            items=trans.apply('H24',original)
        out=[];count=Counter()
        for o in items:
            i=o['id'];m=o['move']
            if o['role']=='capped_v':
                index=count[m];count[m]+=1
                if index>=6 and self.ends:
                    v=np.array(o['vertices']);top=v[:,2]>5
                    y=v[top,1]
                    f=(y+70.15)/(RUN/8)+(.25 if m==2 else 0)-index
                    assert f.min()>-1e-8 and f.max()<1+1e-8
                    a,b=self.ends[min(1,index-6)]
                    v[top,2]=27.48-6*(-24.725-y)/RUN+np.minimum(np.abs(v[top,0]),5.03)-1.4+a+(b-a)*f
                    o=piece(i,o['role'],v.tolist(),m)
            if i in [66,67] and self.roof:
                v=np.array(o['vertices'])
                for row in v:
                    if row[2]<60:row[2]=np.interp(row[1],[-30,-21.675,-12.675],[48.6,self.roof+self.drop,self.roof])
                o=piece(i,o['role'],v.tolist())
            if self.stroke and i in (69,95):
                # Split the fixed guides around a through-slot with 0.25 mm vertical running clearance.
                s=-1 if i==69 else 1
                for a,b in [(21.96552658,22.60),(25.10,37.)]:
                    out.append(plate(i,o['role'],s*4.875,s*31,-12.675,12.675,a,b))
                continue
            out.append(o)
        assert count=={1:8,2:9}
        if self.stroke:
            for side,sgn in enumerate([-1,1]):
                section=[(5.05,22.85),(5.05,23.30),(7.25,24.85),(36,24.85),(36,22.85)]
                out.append(piece(132+side,['support_left','support_right'][side],
                    [[sgn*x,y,z] for x,z in section for y in [-12.0,12.0]],5+side))
        return out
    def register(self):
        a=self.label()
        assert a not in CHANGES
        add(a,STAGES[QUARTER],base=QUARTER)
        settings[a]=settings[QUARTER];cores[a]=cores[QUARTER]
        CHANGES[a]=self
        return a

CHANGES={}
variants=[
 Transfer('stock',(),3.2,1.8,1.2,0),
 Transfer('ease',((.8,-.65),(.15,-.4)),2.3,2.5,.85,36.4),
 Transfer('dip',((1.6,-1.65),(-.55,-1.3)),1.35,1.55,1.1,36),
 Transfer('crest',((1.3,-.75),(1.65,.2)),4.2,2.,1.05,37.4)]
ARMS=[replace(c,stroke=stroke).register() for c in variants for stroke in (0,3.4)]
old_shape=rails.reshape
def changes(name,drum,parts):
    if name in CHANGES:
        assert drum=='H24'
        return CHANGES[name].geometry()
    return old_shape(name,drum,parts)
rails.reshape=changes
base_motion=engine.motion
engine.motion=lambda name:base_motion(name)+[CHANGES[name].stroke if name in CHANGES else 0]
def validate():
    assert engine.walls('stock','H24')==engine.walls(QUARTER,'H24')
    assert len({engine.walls(k,'H24') for k in ARMS})==len(ARMS)
    for n,c in CHANGES.items():
        assert engine.motion(n)[:-1]==engine.motion(QUARTER)[:-1]
        assert c.stroke<5.05
        for o in shape(n,'H24'):
            v=np.array(o['vertices'])
            if o['move'] in [1,2]:
                assert v[:,1].max()+2.7<=-21.675-.34
            if o['move'] in [5,6]:assert v[:,2].min()>22.6 and max(abs(v[:,1]))<=12
if __name__=='__main__':
    validate()
    print(ARMS,flush=True)
    run_many('screen',ARMS,DEVELOP,workers=13)
