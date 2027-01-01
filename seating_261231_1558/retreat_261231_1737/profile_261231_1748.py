"""Follow-up study. Shoe pitch and location, floor friction and opening direction.
Changes are applied to XML and recompiled so the collider broad phase is rebuilt.
"""
from calibrated_261231_1743 import Calibrated, lib, HERE, mj, vec, FIELDS
import csv, gzip, math, random, time, multiprocessing as mp
from datetime import datetime
import numpy as np
import xml.etree.ElementTree as ET

import ctypes as ct
import calibrated_261231_1743 as core
lateral=ct.CDLL(str(HERE/'lateral_261231_1748.dylib')).test
lateral.argtypes=core.driver.argtypes
lateral.restype=core.driver.restype
core.driver=lateral

class Profile(Calibrated):
    def __init__(self,case,design,delta,dt=.00025,grip=.83,track=.23):
        pitch,near,floor=design
        super().__init__(case,angle=23,shoe=.54,plan=10,delta=delta,dt=dt,grip=grip,track=track)
        doc=ET.fromstring(self.xml)
        pad=doc.find(".//geom[@name='shoe']")
        pos=np.fromstring(pad.get("pos"),sep=' ')
        _,b,c=np.fromstring(pad.get("size"),sep=' ')
        rad=math.radians(pitch)
        # Shift the low edge toward the gate, with at least 0.10 mm mechanical clearance.
        if near:pos[1]=-.70-b*math.cos(rad)-c*abs(math.sin(rad))
        pos[2]+=b*abs(math.sin(rad))+c*(math.cos(rad)-1)
        assert pos[1]+b*math.cos(rad)+c*abs(math.sin(rad))<-.60001
        pad.set('pos',vec(pos))
        pad.set('euler',vec([-rad,0,0]))
        plate=doc.find(".//geom[@name='floor']")
        if 'side' in floor:
            doc.find(".//geom[@name='floor']/../joint").set('axis','1 0 0')

        if 'slip' in floor:plate.set('friction','.12 .003 .026')
        self.xml=ET.tostring(doc,encoding='unicode')
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
        assert bool(self.model.jnt_axis[3,0]>.9)==("side" in floor)

DESIGNS={f'{p}_{n}_{f}':(p,n,f) for p in (0,8,16) for n in (0,1) for f in ('base','slip','side')}
def challenge_cases():
    with gzip.open(HERE/'selected_261231_1741.csv.gz','rt') as stream:
        trouble={int(r['case']) for r in csv.DictReader(stream) if r['clean']=='0'}
    return sorted(trouble | set(random.Random(4811).sample(sorted(set(range(len(lib.cases)))-trouble),40)))

def evaluate(job):
    case,rep,seed,options,dt,grip,track=job
    delta=np.random.default_rng(seed+100000000).uniform(-.10,.10,6)
    rows=[]
    for name in options:
        a=Profile(case,DESIGNS[name],delta,dt=dt,grip=grip,track=track)
        r,_=a.run(seed,8,draw=.110)
        assert r['initial_mm']<1e-5 and r['code']!=-4
        rows.append([case,a.id,rep,seed,name,dt,grip,track,*[f'{v:.9g}' for v in delta],r['code'],*[f'{r[k]:.7g}' for k in FIELDS]])
    return rows

def execute(tag,cases,reps,options,base,settings,workers=6):
    jobs=[(i,j,base+1000*i+j,options,*s)for i in cases for j in range(reps)for s in settings]
    random.Random(2854).shuffle(jobs)
    path=HERE/datetime.now().strftime(tag+'_%y%m%d_%H%M.csv.gz')
    start=time.time()
    score={k:0 for k in options}
    with gzip.open(path,'xt',newline='',compresslevel=3)as f,mp.get_context('spawn').Pool(workers)as pool:
        w=csv.writer(f)
        w.writerow('case row round seed profile dt grip track errL errW errH lotL lotW lotH code'.split()+FIELDS)
        for j,results in enumerate(pool.imap_unordered(evaluate,jobs,chunksize=4),1):
            for r in results:
                w.writerow(r)
                score[r[4]]+=int(r[-1])
            if j%900==0 or j==len(jobs):print(path,j,len(jobs),round(time.time()-start,1),sorted(score.items(),key=lambda a:-a[1]),flush=True)
if __name__=='__main__':execute('profile',challenge_cases(),3,list(DESIGNS),1520300000,[(.00025,.83,.23)])
