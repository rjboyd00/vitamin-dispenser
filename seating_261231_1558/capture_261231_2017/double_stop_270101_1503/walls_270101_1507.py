"""Continuous rib slopes, axial guidance, and an optional shallow V bed in a 17.7 mm insert."""
from family_270101_1506 import *
from fixture_261231_1615 import vec
@dataclass(frozen=True)
class Shape17(Rack):
    crown:float=17.70-BASE
    bot:float=3.385
    top:float=3.385
    flare_in:float=0.
    ledge:float=0.
    inner:float=1.5
    cover:float=0.
    throat:float=0.
    def apply(self,s):
        super().apply(s)
        length,_,height=s.pocket
        assert self.top+self.flare_in<=3.68 and self.bot<=self.top
        for i in (102,103):
            item=ET.fromstring(s.assets[i])
            v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3);sign=np.sign(v[0,0])
            for a in v:
                if abs(a[0])>4.:continue
                a[0]=sign*((self.bot if a[2]<20 else self.top)+(self.flare_in if a[1]<0 else 0))
            item.set('vertex',vec(v))
            s.assets[i]=ET.tostring(item,encoding='unicode')
        # The historical score uses a rectangle. Keep the tighter of the old box and the new upper span.
        s.pocket=(length,min(3.385,self.top+self.flare_in),height)
        if self.ledge:
            k,=[j for j,obj in enumerate(s.mechanism)if 'name="drum"' in obj]
            parts=''.join(s.hull([[x*side,y,z]for x,z in [(self.inner,height),(self.bot,height),
                (self.bot,height+self.ledge)]for y in (-12.20,s.face)])for side in (-1,1))
            s.mechanism[k]=s.mechanism[k].replace('</body>',parts+'</body>')
        if self.cover:
            # Free opening above the ramp is the variable. Leave 0.6 mm at the end of the open jaws.
            pts=[(-21.675,27.2+self.cover+4),(-12.675,24.+self.cover),(s.face-.25,24.+self.cover)]
            for (a,l),(b,h) in zip(pts,pts[1:]):
                s.static.append(s.hull([[x,y,z]for x in (-4.50,4.50)for y,u in [(a,l),(b,h)]for z in (u,u+2.)]))
        if self.throat:
            for j,sign in enumerate((-1,1)):
                item=ET.fromstring(s.assets[3+j])
                v=np.fromstring(item.attrib['vertex'],sep=' ').reshape(-1,3)
                for p in v:
                    if abs(p[0])<2. and p[1]>-15.:p[0]=sign*self.throat
                item.set('vertex',vec(v))
                s.assets[3+j]=ET.tostring(item,encoding='unicode')
sharp=Shape17('sharp',bot=3.1,top=3.66)
guide=Shape17('guide',bot=3.20,top=3.66)
vee=Shape17('vee',ledge=.52,inner=.7)
wall_options=[Shape17('close',bot=3.20,top=3.2),Shape17('open',bot=3.66,top=3.66),
      sharp,guide,Shape17('axial',bot=3.15,top=3.3,flare_in=.35),
      Shape17('nudge',ledge=.31),vee,Shape17('twin',ledge=.65,inner=1.5),
      Shape17('mouth',throat=2.95),Shape17('channel',throat=1.0),
      Shape17('low_brow',cover=4.6),Shape17('high_brow',cover=6.4)]
def run_wall(job):return compare(job,wall_options,413000000)
if __name__=='__main__':
    trials=plans(BOTH,range(10))
    np.random.default_rng(1559).shuffle(trials)
    run_batch(trials,OUT_J/'walls_270101_1507.csv.gz',run_wall,5)
