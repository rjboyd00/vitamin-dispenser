"""Study settling after jaw closure and real-time detection with a second transverse port."""
from reference_270101_1314 import *
class Dual(Run):
    solver=staticmethod(engine(here/'delay_270101_1315.cpp'))
    def __init__(self,*args):
        super().__init__(*args)
        rng=np.random.default_rng(self.key+2724802)
        stress=self.meta['stress']
        self.dy2,self.uz2=rng.normal(0,[.08,.06])*stress
        more=np.zeros(512)
        for t in np.flatnonzero(rng.random(511)<.001*stress):more[t:t+2]=rng.choice([-1.,1.])
        self.errors=np.r_[self.errors,more]
    def settings(self,c):
        return super().settings(c)+[self.opt.beam==-6.75 and 'dual' in self.opt.name,self.dy2,self.uz2,self.opt.after]
    def trial(self):
        r=super().trial()
        r.update(extra_waits=int(self.arrays[-1][74]),delay_ticks=self.opt.after,
           dual='dual' in self.opt.name,dy2=self.dy2,uz2=self.uz2)
        if r['dual']:r['clipping']|=math.hypot(self.dy2,self.uz2)>=.15
        return r
later1=replace(couple,name='single_mid',beam=-6.75)
dual=replace(later1,name='dual_mid')
pause=replace(ref,name='settle',after=14)
options=[ref,pause,couple,later1,dual,replace(dual,name='dual_wait',after=14),replace(dual,name='dual_lowcheck',mode=3),
        replace(couple,name='wait_deck',after=14)]
def new_panel(per=20):
    rng=np.random.default_rng(983761128)
    with gzip.open(here.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt') as stream:
        rows=list(csv.DictReader(stream))
    used=set(assignment)|set(hold)|{lib.cases[i]['id']for i in PANEL}
    out={}
    for cls in choices:
        pool=[int(r['row'])for r in rows if int(r['row'])not in used and r[str(cls.target)+'_10']in ('ellipsoid','hull')]
        for i in rng.choice(pool,per,replace=False):
            i=int(i)
            assert lib.cases[i]['id']==i and active(i)
            out[i]=cls
            used.add(i)
    assert len(out)==3*per
    return out
if __name__=='__main__':
    if sys.argv[-1]=='transfer':
        models=new_panel()
        run_batch(plans(models,range(3)), 'transfer_270101_1315.csv.gz',
             partial(matched,opts=[stock,ref],models=models,offset=121000000,trial=Dual),5)
    else:
        run_batch(plans(assignment,[0]),'delay_270101_1315.csv.gz',partial(matched,opts=options,trial=Dual),5)

