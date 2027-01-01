"""Reproduce one observed event and test the same pack with refined time steps."""
from pathlib import Path
import sys,math,csv,json,datetime as dt
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from tilt_261229_2330 import CheckedBottle,CheckedTrial,np,mj
from profiles_261229_2304 import vertices
from trial_261229_2305 import orientations
ARCHIVE=HERE.parent/'results/pilot_261229_2330'
CONFIG=json.loads(next(ARCHIVE.glob('config*.json')).read_text())
C=next(c for g in CONFIG['groups'] for c in g['configs'] if c['name']=='O.direct.30' and c['pill']=='zetia')
SEED=3014
ORIGINAL=next(r for r in csv.DictReader(next(ARCHIVE.glob('cycles*.csv')).open()) if r['design']==C['name'] and r['pill']==C['pill'] and int(r['seed'])==SEED)
class Verify(CheckedTrial):
    def __init__(self,c,initial,split):
        super().__init__(c,initial,SEED)
        self.split=split
        self.poses=[]
        self.snap()
    def snap(self):
        self.poses.append((self.d.time,self.angle[0],self.s.q.copy()))
    def advance(self,goal,speed):
        result=super().advance(goal,speed)
        self.snap()
        return result
    def partturn(self,goal):
        if self.split and math.isclose(goal,math.pi):
            self.steps*=round(self.dt/self.split)
            self.dt=self.m.opt.timestep=self.split
        return super().partturn(goal)

def evidence(sim,seq,stem):
    times,angles,q=map(np.array,zip(*sim.poses))
    ids=[1,8]
    xyz=q[:,ids,:3]
    mat=orientations(q[:,ids].reshape(-1,7)).reshape(-1,2,3,3)
    points=vertices(C) @ mat.swapaxes(-1,-2)+xyz[:,:,None,:]
    co,si=np.cos(angles),np.sin(angles)
    spin=np.zeros((len(angles),3,3))
    spin[:,0,0]=spin[:,2,2]=co
    spin[:,1,1]=1
    spin[:,0,2]=si
    spin[:,2,0]=-si
    rotor=points@spin[:,None]
    x,y,z=rotor.transpose(3,0,1,2)
    extent=np.hypot(x,z).max(axis=2)
    flange=C['r']+np.maximum(z-C['flare_z'],0)*C['flare']/(23-C['flare_z'])
    margins=np.stack((z.min(2)-C['seat'],C['span']/2-np.abs(y).max(2),(flange-np.abs(x)).min(2),22.5-extent),axis=-1)
    carry=(angles>np.deg2rad(45))&(angles<np.deg2rad(110))
    assert carry.any()
    d=dict(carry_45_110_minimum_margins=margins[carry].min(axis=0).round(5).tolist(),
           margin_key=['floor','axial','side','nominal_bore'],times={},samples=[])
    for deg in (0,45,90,110,135,160):
        k=np.abs(times-seq['pause']-C['dwell']).argmin() if deg==0 else np.abs(angles-np.deg2rad(deg)).argmin()
        d['samples'].append(dict(angle_deg=round(math.degrees(angles[k]),4),t=round(times[k],6),center=xyz[k].round(4).tolist(),rotor_center=(xyz[k]@spin[k]).round(4).tolist(),margins=margins[k].round(5).tolist()))
    for j,pill in enumerate(ids):
        d['times'][pill]={}
        for tag,val in [('center_below_-29',xyz[:,j,2]+29),('whole_mesh_below_-31',points[:,j,:,2].max(1)+31),('center_below_-32',xyz[:,j,2]+32)]:
            ix=np.flatnonzero((val[:-1]>=0)&(val[1:]<0))+1
            assert len(ix)==1
            d['times'][pill][tag]=round(float(times[ix[0]]),7)
        in_chute=(points[:,j,:,2]<=-22)&(points[:,j,:,2]>=-31)
        d['times'][pill]['max_abs_x_below_-22_to_-31']=round(float(abs(points[:,j,:,0][in_chute]).max()),5)
        d['times'][pill]['max_abs_y_below_-22_to_-31']=round(float(abs(points[:,j,:,1][in_chute]).max()),5)
    np.savez_compressed(stem.with_suffix('.npz'),time=times,angle=angles,ids=ids,centers=xyz,vertices=points,rotor=rotor,clearances=margins)
    return d

def main():
    stamp=dt.datetime.now().strftime('%y%m%d_%H%M')
    stem=HERE/f'pair_{stamp}'
    log=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(log.append)
    try:
        initial=CheckedBottle(dict(C,step=.00025,mu=.3)).pack(SEED)
        data=dict(seed=SEED,config=C,engine=mj.__version__,runs=[])
        for tag,step,after in [('pilot',.00025,None),('full_half',.000125,None),('full_quarter',.0000625,None),('carry_half',.00025,.000125),('carry_quarter',.00025,.0000625)]:
            trial=Verify(dict(C,step=step),initial,after)
            r,=trial.run(1)
            r.update(batch_limit_samples=trial.full,batch_samples=trial.count,warnings=' | '.join(sorted(set(log))))
            assert r['start_signature']==ORIGINAL['start_signature']
            if tag=='pilot':
                diff={k:(str(v),ORIGINAL[k]) for k,v in r.items() if str(v)!=ORIGINAL[k]}
                assert not diff,diff
                data['matched_fields']=len(r)
                data['geometry']=evidence(trial,r,stem)
                print(data['geometry'],flush=True)
            data['runs'].append(dict(tag=tag,**r))
            print(tag,r['status'],r['drops'],r['exits'],r['pinch_ms'],r['chute_txyz'],r['rotor_overlap_mm'],flush=True)
        with stem.with_suffix('.json').open('x') as f:json.dump(data,f,indent=2)
    finally:mj.set_mju_user_warning(old)

if __name__=='__main__':main()
