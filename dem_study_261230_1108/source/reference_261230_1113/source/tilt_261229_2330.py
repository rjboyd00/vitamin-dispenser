"""A setting is a fixed pocket and a fixed guide. No per-pill fitting in dynamics."""
from batch_261229_2305 import CheckedBottle,CheckedTrial,ROOT,DATA,model,mj,np,datetime,Path,csv,time,json,ProcessPoolExecutor
import math,sys,traceback,io
from collections import Counter

# Axial span, width at floor, depth at center, final gap between covers [mm].
PILOT={
 'S':(4.35,8.45,7.95,5.10),'M':(4.95,10.3,9.60,5.50),
 'D':(5.1,9.1,11.50,5.55),'O':(11.25,4.65,4.95,11.90),
 'G':(12.45,5.80,5.55,13.10),'C':(20.25,7.05,8.6,20.9),
 'L':(22.85,8.55,8.20,23.5),'X':(26.20,9.5,8.98,26.65)}
CASES={k:dict(pill=k,label=name,shape=s,length=l,diameter=w,thickness=h,mass=m) for k,(name,s,l,w,h,m) in DATA.items()}
CASES['DS9']=dict(pill='DS9',label='Zinc DS9',shape='capsule',length=21.13,diameter=7.61,thickness=7.61,mass=.7)
ASSIGN=dict(far5='S',adderall='M',far10='D',zoloft='O',zetia='O',d3='G',multi='C',DS9='L',oil='X')

def config(p,key,drum,angle,chute,n=16,**over):
    c=model('oil','guided')
    y,x,d,gap=map(float,drum)
    assert 0<y<27 and x<13 and d<13.7 and 0<gap<=30.4
    c.update(p)
    c.update(name=f'{key}.{chute}.{angle}',drum=key,chute=chute,tilt=float(angle),fill=n,sealed=True,span=y,r=x/2,
        seat=22-d,flare_z=min(20.05,22-d*.38),lane=gap,guide=gap<30.4,taper=[26,45])
    if chute=='early':
        # Angle the end covers earlier, making a long, narrow vertical section.
        c.update(taper=[32,51])
    elif chute=='direct':
        # Remove the overhead step. Same bore and outlet as the original.
        c.update(left=[[-8.2,0],[-8.2,23],[-17.,52]],
                 right=[[5.7,0],[5.7,26],[15.,52]],taper=[28,50])
    else:assert chute=='shelf'
    c.update(over)
    return c

def execute(task):
    configs,seed,turns=task
    warning=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warning.append)
    out=[]
    try:
        c0=configs[0]
        initial=CheckedBottle(dict(c0,step=.00025,mu=.3)).pack(seed)
        w0=tuple(warning)
        for c in configs:
            warning.clear()
            try:
                t=CheckedTrial(c,initial,seed)
                seq=t.run(turns)
                issues=list(w0)+warning
                for r in seq:
                    r.update(batch_limit_samples=t.full,batch_samples=t.count,warnings=' | '.join(sorted(set(issues))))
                out.append((seq,issues))
            except Exception:
                out.append(([],[traceback.format_exc()]))
        return out
    except Exception:
        return [([],[traceback.format_exc()]) for c in configs]
    finally:mj.set_mju_user_warning(old)

def run(tag,groups,workers=12):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/'results'/f'{tag}_{stamp}';folder.mkdir()
    print(folder,flush=True)
    t0=time.time()
    jobs=[(cfgs,s,n) for cfgs,seeds,n in groups for s in seeds]
    spec=dict(groups=[dict(configs=cs,seeds=list(ss),turns=n) for cs,ss,n in groups],
        pack=dict(step=.00025,mu=.3),engine=mj.__version__,numpy=np.__version__,python=sys.version.split()[0])
    (folder/f'config_{stamp}.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False))
    # Balance heterogeneous trials without changing any seeded start.
    np.random.default_rng(716).shuffle(jobs)
    nrows=0; issues=[]; writer=None
    f=io.StringIO(newline='')
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for (configs,s,n),out in zip(jobs,pool.map(execute,jobs)):
            for c,(seq,w) in zip(configs,out):
                if w:
                    issues.append(dict(pill=c['pill'],design=c['name'],seed=s,issues=w))
                    print('inspect',c['pill'],c['name'],s,str(w)[:260],flush=True)
                if seq:
                    if writer is None:
                        writer=csv.DictWriter(f,fieldnames=list(seq[0]));writer.writeheader()
                    writer.writerows(seq);nrows+=len(seq)
    data=f.getvalue()
    dest=folder/f'cycles_{stamp}.csv'
    with dest.open('x',newline='') as file:file.write(data)
    assert dest.read_bytes()==data.encode() and nrows>0
    (folder/f'diagnostics_{stamp}.json').write_text(json.dumps(issues,indent=2))
    print(nrows,'turns',round(time.time()-t0,1),'seconds',len(issues),'issues',flush=True)
    return folder

if __name__=='__main__':
    groups=[]
    for p,k in ASSIGN.items():
        for chute in ('shelf','early','direct'):
            groups.append(([config(CASES[p],k,PILOT[k],a,chute) for a in [0,15,30]],range(3011,3015),1))
    run('pilot',groups)
