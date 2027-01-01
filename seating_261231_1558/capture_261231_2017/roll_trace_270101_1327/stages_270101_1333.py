"""Stage of sustained edge capture and transient rolls. Face tilt and long-axis pitch are against world vertical and horizontal."""
import numpy as np,io,zipfile,csv
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
rows=list(csv.DictReader(open(D.parent/'landing_270101_1307'/'edge_rolls_270101_1323.csv')))
def episodes(cond):
    return np.flatnonzero(np.diff(np.r_[0,cond,0])).reshape(-1,2)
def angles(z):
    w,x,y,b=z[:,3:7].T
    tilt=np.degrees(np.arccos(np.clip(abs(2*(w*x+y*b)),0,1)))
    pitch=np.degrees(np.arcsin(np.clip(abs(1-2*(x*x+y*y)),0,1)))
    yaw=np.degrees(np.arctan2(abs(2*(x*b+w*y)),abs(2*(y*b-w*x))))
    return tilt,pitch,yaw
def stage(y,z):
    return 'neck'if z>43 else 'stairs'if y<-21.675 else 'ramp'if y<-12.675 else 'mouth'if z>=22 else 'pocket'

def measure(row,v):
    z=v['motion'];t=v['ticks']*float(row['us'])*.001
    tilt,pitch,yaw=angles(z)
    x,y,h=z[:,:3].T
    edge=(tilt>75)&(pitch<20)
    masks=z[:,9].astype(int)
    gate=z[:,8];d=np.degrees(z[:,7])
    def first(s):return np.flatnonzero(s)[0]
    ramp=first((y>=-21.675)&(h<=43));lip=first((y>=-12.675)&(h<=43))
    drop=first((y>=-12.675)&(h<=22))
    jaw=first(gate>.05)
    open_=first(d>=-1)
    def before(ms):return int(np.searchsorted(t,max(0,t[drop]-ms)))
    # Body center may rebound over the 22 mm plane before settling.
    descend=1+np.where((h>22)|(y<-12.675))[0][-1]
    slices=np.r_[t,t[-1]]
    spans=[(a,b,slices[b]-slices[a])for a,b in episodes(edge)]
    persistent=[a for a,b,duration in spans if duration>=40]
    onset=spans[-1][0] if edge[-1] else None
    kind='edge' if float(row['tilt'])>75 else 'flat' if float(row['tilt'])<=5 else 'mid'
    assert edge[-1]==(kind=='edge')
    p=before(80);end=int(np.searchsorted(t,t[drop]+25))
    clock10=np.isclose(t%10,0,atol=.0001)
    short=sum(not np.any(clock10[a:b])for a,b,_ in spans)
    contact=lambda bit:bool((masks[p:end]&bit).any())
    jp=(masks[p:end]>>5)&3
    bridge=(masks[p:end]&16)>0
    during=(((masks>>5)&3)!=0)&((masks&16)!=0)
    rec={k:row[k] for k in ['case','seed','load','us','shape','rep','tilt','diagnosis','contact_45','intact_check']}
    rec.update(group=kind,first_edge=stage(y[spans[0][0]],h[spans[0][0]])if spans else '',
        first_40ms=stage(y[persistent[0]],h[persistent[0]]) if persistent else '',
        final_stage=stage(y[onset],h[onset]) if onset is not None else '',
        delay_ms=round(t[onset]-t[drop],5)if onset is not None else '',
        stable_ms=round(t[-1]-t[onset],5)if onset is not None else '',
        last_drop=t[descend],recrossed=descend!=drop,before_open=t[lip]<t[open_],
        jaw_move=gate[drop]>.05 and gate[drop]<3.35,early_transient=any(b<=drop for a,b,_ in spans),
        edge_visits=len(spans),missed_visits=short,bilateral=bool((jp==3).any()),
        jaw_rotor=bool((bridge&(jp!=0)).any()),jaw_rotor_all=during.any(),
        both_jaws_all=np.any((masks&96)==96),jaw=contact(96),other=contact(512),
        min_tilt_80=float(min(tilt[p:drop+1])),cross_x=float(x[drop]),min_pitch=float(pitch[p:drop+1].min()))
    marks={'ramp':ramp,'lip':lip,'open':open_,'jaw_start':jaw,'minus50':before(50),'down':drop,
        'plus25':min(end,len(t)-1),'command':len(t)-1}
    if onset is not None:marks['edge']=onset
    if persistent:marks['sustained']=persistent[0]
    stage_rows=[]
    for name,j in marks.items():
        rec[name+'_tilt']=tilt[j]
        stage_rows.append(dict(seed=row['seed'],case=row['case'],group=kind,stage=name,time_ms=round(t[j],6),
            x=x[j],y=y[j],z=h[j],face_tilt=tilt[j],axis_pitch=pitch[j],axis_yaw=yaw[j],
            rotor_angle=d[j],one_jaw_mm=gate[j],contact_mask=masks[j]))
    return rec,stage_rows

if __name__=='__main__':
    out=[];marks=[]
    with zipfile.ZipFile(D/'rolls_270101_1329.zip')as f:
        for row in rows:
            with np.load(io.BytesIO(f.read(row['seed']+'.npz')))as v:
                a,b=measure(row,v)
            out.append(a);marks.extend(b)
    for kind in ['edge','flat','mid']:
        a=[r for r in out if r['group']==kind];print(kind,len(a))
        print(Counter(r['first_40ms']for r in a),Counter(r['final_stage']for r in a),sum(r['missed_visits']for r in a),sum(r['edge_visits']for r in a))
        print([(key,sum(bool(r[key])for r in a)) for key in ['before_open','jaw_move','early_transient','bilateral','jaw_rotor','jaw_rotor_all','jaw','other','recrossed','missed_visits']])
        print('angles',[(key,round(float(np.median([r[key+'_tilt']for r in a])),1))for key in ['ramp','lip','minus50','down','plus25','command']])
        print('flat within 80',sum(r['min_tilt_80']<=5 for r in a),'x',round(float(np.median([r['cross_x']for r in a])),3))
        if kind=='edge':
            for k in ['delay_ms','stable_ms']:print(k,np.percentile([r[k]for r in a],[0,25,50,75,100]))
    for name,group in [('events',out),('stages',marks)]:
        with open(D/(name+'_270101_1333.csv'),'x')as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in group for k in r)))
            w.writeheader();w.writerows(group)

