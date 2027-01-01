"""Static edge-on channel in the existing L insert and a separate pose screen for oval tablets and caplets."""
from pathlib import Path
import sys,xml.etree.ElementTree as ET
WORK=Path(__file__).resolve().parent
LAND=WORK.parent/'landing_270101_1307'
sys.path.insert(0,str(LAND))
from permit_270101_1319 import *
from session_270101_1312 import examine,clearance,rot,ac
class OnEdge(Narrow):
    channel=5.6
    shelf=15.15
    def track(self):
        super().track()
        length,half,floor=self.pocket
        assert abs(half-3.385)<1e-7 and abs(floor-16.1034605355)<1e-6
        for k in [83,102,103]:
            a=ET.fromstring(self.assets[k]);v=np.fromstring(a.attrib['vertex'],sep=' ').reshape(-1,3)
            inds=abs(v[:,2]-floor)<1e-5
            assert inds.sum()==4
            v[inds,2]=self.shelf
            if k!=83:
                inner=abs(abs(v[:,0])-half)<1e-6
                assert inner.sum()==4
                v[inner,0]=np.sign(v[inner,0])*self.channel/2
            a.set('vertex',' '.join(map(str,v.ravel())))
            self.assets[k]=ET.tostring(a,encoding='unicode')
        self.pocket=(length,self.channel/2,self.shelf)
cases={i:cls for i,cls in new_panel().items()if cls==Narrow}
old=[r for r in csv.DictReader(gzip.open(LAND/'local_270101_1319.csv.gz','rt')) if int(r['case'])in cases]
assert len(cases)==20 and len(old)==180
def run_one(ob):
    q,cls,us=ob
    i=int(q['case']);job=(i,q['load'],int(q['rep']),us,1)
    tr=make_trial(job,guarded,{i:cls},121000000,Local)
    r=tr.trial();s=tr.s;x,st,ev,rep=tr.arrays
    assert r['pose']==q['pose'] and r['seed']==int(q['seed'])
    if cls==Narrow and us==62.5:
        for k in ('prefix','safe_check','lower','pinch_flag','overlap_flag','turn','diagnosis','outcome'):assert str(r[k])==str(q[k]),(i,k,q[k],r[k])
    t=r['turn'];eligible=r['shape']in ('caplet','oval')
    check=dict(design=cls.__name__,channel_mm=s.pocket[1]*2,shelf_mm=s.pocket[2],eligible=eligible,
        edge_candidates=0,edge_seat=False,edge_delivery=False,margin_delivery=False,edge_axis_deg='',vertical_deg='',
        profile_side='',entry_clear='',stop_clear='',rim_clear='',base_gap='',follower_min='',rotor_touch='',
        angled_exit=False,edge_pose=False)
    if not r['unresolved'] and t>=2:
        dr=x[:,s.model.joint('drum').qposadr[0]]
        poses=x[:,-s.n*7:].reshape(len(x),s.n,7)
        idx=(int(r['exit_mask']).bit_length()-1) if r['exits']==1 else int(np.argmax(poses[t,:,1]))
        data=dict(q=x,st=st);info=[]
        for j in range(s.n):
            a=examine(s,data,{k:str(v) for k,v in r.items()},j,t)
            mats=[rot(dr[k])@rotation(poses[k,j,3:])for k in range(t-2,t+1)]
            a['axis']=max(ac(v[1,2])for v in mats)
            a['vertical']=max(ac(v[2,0])for v in mats)
            a['edge']=eligible and r['opened'] and a['fit'] and max(a['axis'],a['vertical'])<=3
            info.append(a)
        a=info[idx]
        c=clearance(s,data,r,idx,t)
        num=sum(bool(z['edge'])for z in info)
        proper=num==1 and a['edge']
        safe=proper and r['clean_cross'] and r['angle_end']>178 and not r['trip'] and not r['gate_miss'] and not r['escaped'] and not r['clipping']
        check.update(edge_candidates=num,edge_seat=bool(proper),edge_delivery=bool(safe),
            margin_delivery=bool(safe and a['rim']>=.395 and min(a['side'],a['axial_entry'],a['axial_stop'])>=.05),
            edge_axis_deg=a['axis'],vertical_deg=a['vertical'],profile_side=a['side'],entry_clear=a['axial_entry'],
            stop_clear=a['axial_stop'],rim_clear=a['rim'],base_gap=a['base_max'],follower_min=c['follower_margin'],
            rotor_touch=c['follower_rotor'],angled_exit=bool(eligible and r['counted_one']and a['tilt']>75),
            edge_pose=bool(eligible and max(a['axis'],a['vertical'])<=3))
    return {**r,**check}
def execute(jobs,out):
    with ThreadPoolExecutor(2) as p,open(WORK/out,'x') as stream:
        wr=None
        for j,r in enumerate(p.map(run_one,jobs)):
            if not wr:wr=csv.DictWriter(stream,fieldnames=list(r));wr.writeheader()
            wr.writerow(r);stream.flush()
            if j%12==0:print(j,r['case'],r['design'],r['outcome'],r['edge_delivery'],flush=True)
if __name__=='__main__':
    rows=[r for r in old if r['rep']=='0']
    execute([(r,cls,62.5)for r in rows for cls in (Narrow,OnEdge)],'pilot_270101_1329.csv')
