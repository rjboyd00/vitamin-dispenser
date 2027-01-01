"""Flat, side, and upright fixed pockets for two sizes of short tablets."""
from tilt_261229_2330 import *
def panel():
    out={}
    for path in [next((ROOT/'refs').glob(pat)) for pat in ('japan_*.csv','supplements_*.csv')]:
        for r in csv.DictReader(path.open()):
            out[r['id']]=dict(pill=r['id'],label=r['label'],shape=r['shape'],length=float(r['length_mm']),diameter=float(r['width_mm']),thickness=float(r['thickness_mm']),mass=float(r['mass_g']))
    out.update(CASES)
    return out

SMALL={'UF':(9.85,5.2,3.15,10.45),'US':(9.85,3.7,4.85,10.45),'UE':(3.7,5.2,9.65,4.35)}
MED={'VF':(12.60,6.10,4.1,13.30),'VS':(12.6,4.55,5.7,13.30),'VE':(4.55,6.10,12.1,5.1)}
if __name__=='__main__':
    source=panel()
    tests=[]
    for names,options in [(['zetia','jp02','jp32'],SMALL),(['zoloft','jp14','jp03'],MED)]:
        for p in names:
            for k,d in options.items():
                trials=[config(source[p],k,d,a,f) for f in ('shelf','direct') for a in (0,15)]
                tests.append((trials,range(3121,3127),1))
    run('posture',tests)
