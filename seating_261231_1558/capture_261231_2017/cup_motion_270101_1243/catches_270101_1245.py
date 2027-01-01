"""Re-run archived releases under a fixed cup. The modified controller only extends observation and logs impact times."""
import sys, os
from pathlib import Path
D=Path(__file__).resolve().parent
B=D.parent/'interlock_270101_1227'
sys.path.insert(0,str(B))
from interlock_270101_1229 import Study,Trial,mj,np,ct,signal,csv,gzip,subprocess,M,dyn,ThreadPoolExecutor
cpp=D/'observe_270101_1245.cpp'
code=(B/'cam_270101_1229.cpp').read_text().replace('double *report){','''double *report,double *hits){
    int tray=mj_name2id(m,mjOBJ_GEOM,"floor");''').replace('k>=done*tick','k>=(done+65)*tick').replace('pos[2]<-65','pos[2]<-160').replace('pos[2]=-100','pos[2]=-200')
code=code.replace('auto&c=d->contact[j];','''auto&c=d->contact[j];
            if(tray>=0 && c.efc_address>=0) for(int h:{0,1}){
                int part=c.geom[h]-tray, id=m->geom_bodyid[c.geom[1-h]]-(m->nbody-n);
                if(part<0 || part>=5 || id<0 || id>=n)continue;
                double *row=hits+12*id;
                if(!row[part])row[part]=t;
                row[5]=max(row[5],-c.dist);
                if(!row[6]){row[6]=t;row[7]=part;
                   for(int ax=0;ax<3;ax++)row[8+ax]=c.pos[ax];}
            }''')
code=code.replace('crossed[i]=1;','''crossed[i]=1;hits[12*i+11]=t+m->opt.timestep;''')
binary=cpp.with_suffix('.dylib')
if not cpp.exists() or cpp.read_text()!=code or not binary.exists():
    cpp.write_text(code)
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(cpp),
                    str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(binary)],check=True)
sim=ct.CDLL(str(binary)).simulate
sim.argtypes=dyn.argtypes+[ct.c_void_p]
sim.restype=ct.c_int
# (lateral offset, y offset, floor depth, floor damping ratio)
variants={'free':(0,0,58,.7),'soft':(0,0,58,.70),'hard':(0,0,58,.20),'partial':(0,23,58,.70),'deep':(0,0,68,.20)}

def boxes(name,settings):
    if name=='free':return ''
    x,y,depth,damp=settings[name]
    rim=depth-23 if name=="lifted" or name.startswith(("limit_","permit_")) else 35
    h=(depth-rim)/2
    out=''
    for part,a,b,c,w,l,t in [('floor',0,0,-depth-1.5,19.6,24.6,1.5),('left',-18.8,0,-rim-h,.8,24.6,h),
        ('right',18.8,0,-rim-h,.8,24.6,h),('near',0,-23.8,-rim-h,18,.8,h),('far',0,23.8,-rim-h,18,.8,h)]:
        ratio=damp if part=='floor' else .335
        tau=.0005 if name=='shorter' else .001
        out+=f'<geom name="{part}" type="box" pos="{x+a} {y+b} {c}" size="{w} {l} {t}" solref="{tau} {ratio}"/>'
    return out
def observe(s,tr,name,settings):
    if name=='free':m,d=s.model,s.data
    else:
        m=mj.MjModel.from_xml_string(s.xml.replace('</worldbody>',boxes(name,settings)+'</worldbody>'))
        d=mj.MjData(m)
        assert [int(m.geom(k).id) for k in ('floor','left','right','near','far')]==list(range(m.geom('floor').id,m.geom('floor').id+5))
    mj.mj_resetData(m,d)
    d.qpos[-7*s.n:]=tr.start.ravel()
    c=signal
    cfg=np.array([1,c.trigger,c.early,c.preload,c.tries,c.wiggle,c.coast,tr.delay,tr.dx,tr.dz,c.cutoff,c.sides],float)
    stride=round(.001/s.dt)
    steps=round(4.1/s.dt)
    x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
    ev=np.zeros((500,10));status=np.zeros(12);noise=np.zeros((500,4));noise[:401]=tr.noise
    hits=np.zeros((s.n,12));signals=[x,st,cfg,noise,ev,status,hits]
    result=sim(m._address,d._address,s.n,steps,stride,*tr.base.drive(),*[v.ctypes.data for v in signals])
    if result>=0: assert result==int(status[5]*10)+651
    return x[:int(st[-1])],st,status,hits,min(result,0)
def encode(values):
    return '|'.join(f'{x:.8g}' for x in sorted(v for v in values if v))
def trial(ref,settings=variants,stamp="270101_1245",prefix="path"):
    i,l,r,us=int(ref['case']),ref['load'],int(ref['rep']),float(ref['us'])
    s=Study(i,l,'shelf',us); tr=Trial(s,i,l,r,us,1)
    assert tr.meta['pose']==ref['pose']
    records=[];movie={};xs=None
    for name,(ax,ay,depth,damp) in settings.items():
        x,st,status,hit,code=observe(s,tr,name,settings)
        if name=='free':xs=x
        y=x[:,-7*s.n:].reshape(len(x),s.n,7)
        if not code:assert np.all(np.isfinite(y))
        first=min((v for v in hit[:,6] if v),default=10.)
        msec=min(len(xs),len(x),int(first*1000)+1)
        matches=np.array_equal(xs[:msec],x[:msec])
        end=(len(y)-1)/1000
        crossings=hit[:,11];exits=st[7+s.n:7+2*s.n]
        old=int(ref['end'])/100
        mask=sum(1<<j for j,t in enumerate(exits) if 0<t<=old+1e-9)
        if name=='free':assert mask==int(ref['exit_mask']) and int(status[3])==int(ref['turn']),(ref,mask)
        caught=[];rests=[];rise=[];speed=[];bounce=[];margins=[]
        for j,t in enumerate(crossings):
            if t==0: continue
            z=y[:,j,2]
            h=hit[j]
            if h[6]:
                k=int(h[6]*1000)
                speed.append(np.linalg.norm(y[k,j,:3]-y[k-1,j,:3])*1000)
            if h[0]:
                k=int(h[0]*1000)
                rise.append(max(z[k:])-z[k])
                if max(z[k:])>(23-depth if name=="lifted" or name.startswith(("limit_","permit_")) else -35): bounce.append(j)
            p=y[-1,j];mat=np.empty(9);mj.mju_quat2Mat(mat,p[3:])
            v=s.vs[j]@mat.reshape(3,3).T+p[:3]
            margin=min(18-max(abs(v[:,0]-ax)),23-max(abs(v[:,1]-ay)),(23-depth if name=="lifted" or name.startswith(("limit_","permit_")) else -35)-v[:,2].max()-.05,v[:,2].min()+depth)
            margins.append(margin)
            # Preserve the original zero-wall tolerance for the raw run only.
            if settings is variants:
                margin=min(margin+.05,18-max(abs(v[:,0]-ax)),23-max(abs(v[:,1]-ay)))
            if margin>=(0 if settings is variants else -.05) and name!='free' and h[6]:
                caught.append(j)
                # Bound maximum vertex motion to its terminal pose. Require >=100 ms in this band.
                q=y[:,j]
                err=np.linalg.norm(q[:,:3]-p[:3],axis=1)+2*s.radii[j]*np.sqrt(np.clip(1-(q[:,3:]@p[3:])**2,0,1))
                k=np.where(err>.1)[0][-1]+1
                if k<=len(z)-101:rests.append(k/1000)
        record={key:ref[key] for key in 'case shape load rep us stress arm pose outcome'.split()}
        record.update(scenario=name,expected=1,released=int(np.count_nonzero(crossings)),caught=len(caught),stable=len(rests),
                rest_s=max(rests) if rests and len(rests)==len(caught) else '',loss=np.count_nonzero(crossings)-len(caught),
                late=np.count_nonzero(crossings>old+1e-9),end_s=end,exit_s=encode(crossings),impact_s=encode(hit[:,6]),
                solver_code=code,matched=int(matches),turn_s=status[3]/100,prior_end_s=old,prior_exits=ref['exits'],
                throat_exits=np.count_nonzero(exits),floor_hits=np.count_nonzero(hit[:,0]),wall_hits=np.count_nonzero(hit[:,1:5].any(axis=1)),
                rise_mm=round(max(rise),3) if rise else '',com_above_rim_after_floor=len(bounce),speed_mm_s=round(max(speed),2) if speed else '',
                cup_overlap_mm=round(max(hit[:,5]),4),peak_overlap_mm=round(st[0],4),caught_ids='|'.join(map(str,caught)),
                first_parts='|'.join(str(int(h[7])) for h in hit if h[6]),first_horizons=round(first,7) if first<10 else '',wall_floor_margin_mm=min(margins) if margins else '')
        if settings is variants:record.pop("wall_floor_margin_mm")
        records.append(record)
        if (i,l,r) in [(7962,'pile',3),(9013,'pile',2),(2074,'solo',0)]:
            movie[name]=y[::2];movie[name+'_hits']=hit
    if movie:np.savez_compressed(D/f'{prefix}_{i}_{stamp}.npz',vertices=s.vs[0],**movie)
    print(i,l,r,[(rec['scenario'],rec['released'],rec['caught'],rec['stable'],rec['matched']) for rec in records],flush=True)
    return records
if __name__=='__main__':
    allrows=[r for r in csv.DictReader(gzip.open(B/'screen_270101_1229.csv.gz','rt')) if r['arm']=='signal' and int(r['exits'])>0]
    key=lambda r:(int(r['case']),r['load'],int(r['rep']))
    chosen=[(7962,'pile',3),(9013,'pile',2),(2074,'solo',0),(12717,'last2',1)]
    for row in sorted(allrows,key=lambda r: ('solo','last2','pile').index(r['load'])):
        if int(row['case']) not in [k[0] for k in chosen]:chosen.append(key(row))
    order=sorted(allrows,key=lambda r: chosen.index(key(r)) if key(r) in chosen else 100)
    with ThreadPoolExecutor(3) as pool,open(D/'catches_270101_1245.csv','w') as out:
        writer=None
        for rows in pool.map(trial,order):
            if not writer:
                writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader()
            writer.writerows(rows);out.flush()
