from confirm_261230_1536 import *
import math
EXE=ROOT/'build/solo_261230_1536'
def compile_solo():
    EXE.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-O3','-Wall','-std=c++17',str(ROOT/'source/solo_261230_1536.cpp'),'-o',str(EXE)],check=True)
def single(task):
    name,pill,angle,x,us=task
    c=DATA['configs'][BASE][pill]
    s=Setting(zones='12345678',pad_e=.4,pad_mu=.23,pad_k=8000,pad_rr=.008,us=us,shake=0.)
    env,groups=walls(name,c['drum'])
    body=text([x,-58,39,math.sin(math.radians(angle)),math.cos(math.radians(angle)),0,0,0,0,0,0,0])
    stream=s.header(c,1)+body+env+s.laws()+text([c['span'],c['seat'],*motion(name)])+groups
    res=subprocess.run([str(EXE)],input=stream,text=True,capture_output=True)
    if res.returncode:raise RuntimeError((task,res.stderr))
    r,=csv.DictReader(io.StringIO(res.stdout))
    return dict(design=name,pill=pill,drum=c['drum'],diameter=c['diameter'],angle=angle,x=x,us=us,**r)
def sweep(tag,names,poses,us=25,workers=6):
    tasks=[(n,pill,a,x,us) for a,x in poses for pill in DATA['configs'][BASE] for n in names]
    dest=ROOT/'results'/f'{tag}_{stamp()}.csv'
    print(dest,len(tasks),flush=True)
    for n in names:
        for drum in ['H22','H24']:walls(n,drum)
    with dest.open('x',newline='') as f,ThreadPoolExecutor(workers) as pool:
        for i,row in enumerate(pool.map(single,tasks)):
            if not i:w=csv.DictWriter(f,fieldnames=list(row));w.writeheader()
            w.writerow(row);f.flush()
if __name__=='__main__':
    compile_solo()
    sweep('solo',GAPS+['locked','bare','reverse','high','free55','stilled','polished','wrongway','joint','shuttle','fast','airfine','straddle','coarse','incline'],
          [(0,0),(30,-.8),(-45,1.4),(70,-1.4),(90,.8)])
