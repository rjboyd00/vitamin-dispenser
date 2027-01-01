"""Compare actual bodies at the staircase for each closure to the center-under-neck detector."""
from pathlib import Path
import csv, math, sys
from collections import Counter,defaultdict
from statistics import median
from datetime import datetime
from instrument_261231_0101 import HERE,OLD,NAMES
GROUPS={'moving':('left','right'),'ledge':('ledge_l','ledge_r'),'rear':('rear',),'side':('side_l','side_r'),'pair':('pair',),'ramp':('ramp',),'roof':('cover',),'throat':('throat',),'drum':('drum',),'other':('misc','bottle')}
def data(path):
    with open(path) as f:rows=list(csv.DictReader(f))
    groups=defaultdict(list)
    for t in rows:
        d={k:v if k in ('pill','drum') else float(v) for k,v in t.items()}
        d['hh']=(d['length']-d['diameter'])/2
        d['lip']=-12.675 if d['drum']=='H24' else -11.775
        d['nose']=d['y']+abs(d['uy'])*d['hh']+d['diameter']/2-d['lip']
        d['top']=d['z']+abs(d['uz'])*d['hh']+d['diameter']/2
        groups[(t['pill'],t['seed'],t['turn'])].append(d)
    with (HERE/'deck_261231_0031.csv').open() as f:old={(t['pill'],t['seed'],t['turn']):t for t in csv.DictReader(f)}
    out=[]
    for k,seq in groups.items():
        half=max((d for d in seq if d['z']<88),key=lambda d:d['nose'])
        full=[d for d in seq if d['top']<88]
        t=max(full,key=lambda d:d['nose'])
        if not t['drops']:
            a=old[k]
            assert half['id']==int(a['ix']) and abs(half['nose']-float(a['dc']))<1e-5
            assert len(full)==int(a['fully_below'])
        whole_imp={g+'_'+m:sum(t[n+'_'+m] for n in names) for g,names in GROUPS.items() for m in ('pos','neg','z','bn')}
        imp=lambda g:whole_imp[g+'_pos']-whole_imp[g+'_neg']
        s=dict(pill=k[0],drum=t['drum'],seed=int(k[1]),turn=int(k[2]),id=int(t['id']),prior_id=int(half['id']),below=len(full),
               drops=int(t['drops']),clean=int(t['clean']),exited=int(t['exited']),seat=int(t['seat']),nose=t['nose'],x=t['x'],y=t['y'],z=t['z'],
               yaw=math.degrees(math.atan2(abs(t['ux']),abs(t['uy']))),pitch=math.degrees(math.asin(abs(t['uz']))),
               start_y=t['start_y'],forward=t['forward'],reverse=t['reverse'],delta=t['y']-t['start_y'],travel=t['ymax']-t['ymin'],
               lead_change=half['id']!=t['id'],move_fraction=t['on_teeth']/t['ticks'],bridge_fraction=t['both_sides']/t['ticks'],
               cross_fraction=t['crosswise']/t['ticks'],no_rail_fraction=t['off_sides']/t['ticks'],
               brake=max(GROUPS,key=lambda g:whole_imp[g+'_bn']),resist=max(GROUPS,key=lambda g:whole_imp[g+'_neg']),
               net_resist=min(GROUPS,key=imp),support=max(GROUPS,key=lambda g:whole_imp[g+'_z']),
               **{g+'_net':imp(g) for g in GROUPS},**whole_imp)
        for g in ('go','return','riser','pusher','slope','shelf'):
            s[g+'_net']=t[g+'_pos']-t[g+'_neg']
            for m in ('pos','neg','z','bn'):s[g+'_'+m]=t[g+'_'+m]
        for g in ('left','right','ledge_l','ledge_r','rear','side_l','side_r','pair','cover','ramp','throat','drum'):
            s[g+'_fraction']=t[g+'_ticks']/t['ticks']
        s['weight_impulse']=t['mass']*9.81*.56
        out.append(s)
    return out
def group(rows):
    return [s for s in rows if s['drum']=='H24' and s['drops']==0 and s['nose']<-20]
def show(s):
    print(s['pill'],s['seed'],s['turn'],s['id'],s['below'],s['brake'],s['resist'],s['net_resist'],s['support'],*(round(s[k],2) for k in 'nose yaw forward reverse move_fraction bridge_fraction moving_net ledge_net side_net pair_net go_net return_net riser_net pusher_net'.split()))
if __name__=='__main__':
    r=data(max(HERE.glob('contacts*csv')))
    miss=group(r)
    for x in miss:show(x)
    if len(r)==240:
        dest=HERE/f"leaders_{datetime.now().strftime('%y%m%d_%H%M')}.csv"
        with dest.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
        print(dest,len(r),len(miss))
