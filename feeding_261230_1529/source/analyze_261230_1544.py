"""Integrity checks and matched comparisons. Counts refer to model trials."""
from outcomes_261230_1534 import *
from score_261230_1442 import paired,dump,select
from channel_261230_1533 import cases
from screen_261230_1533 import ARMS as A
from second_261230_1535 import ARMS as B
from spacing_261230_1536 import ARMS as C
from confirm_261230_1536 import ARMS as D
from widths_261230_1548 import WIDTHS
from controls_261230_1552 import PAIR
from five_v_261230_1545 import FIVE
from bulk_261230_1539 import ACTIVE
from refine_261230_1540 import NAMES,SUB
from vee_261230_1543 import FAST,SLOW,PANEL
def panel():
    return dict(diagnosis=(['reference'],ARCHIVE,['low23','all_smooth'],[12.5],5),
      screen=(A,SCREEN,['low23'],[25],3),second=(B,SCREEN,['low23'],[25],3),
      spacing=(C,ARCHIVE[24:60],['low23'],[25],3),confirm=(D,TEST,['low23'],[12.5],5),
      bulk=(ACTIVE,ARCHIVE[60:84],['low23','low23_quiet'],[25],3),
      unique=(NAMES,SUB,['low23'],[12.5],5),refine=(NAMES,SUB,['low23'],[25,5],5),
      face=(NAMES,SUB,['all_smooth'],[12.5],5),widths=(WIDTHS,TEST[24:],['low23'],[12.5],5),fixed=(['fixed_flush15'],TEST,['low23'],[12.5],5),
      quiet=(PAIR,TEST,['low23_quiet'],[12.5],5),finer=(PAIR,TEST,['low23'],[5],5),
      vcheck=(FIVE,SUB,['low23'],[12.5],5),vbulk=(FAST+SLOW,ARCHIVE[60:84],['low23'],[25],3))
def checked(tag):
    arms,packs,laws,steps,commands=panel()[tag]
    matrix={(k,p['signature'],l,u) for k in arms for p in packs for l in laws for u in steps}
    out=[]
    for (arm,sig,law,us),rs in group(records(tag),'design','signature','case','us').items():
        matrix.remove((arm,sig,law,float(us)))
        expected,=[p for p in packs if p['signature']==sig]
        s=runscore(rs)
        assert s['cycles']==commands and s['pill']==expected['pill'] and s['seed']==expected['seed']
        assert all(t['status'] in ('complete','timeout','stall') and len(expected['q'])==int(t['stock']) for t in rs)
        exited=[int(t['exited']) for t in rs if int(t['drops'])==1]
        assert len(set(exited))==len(exited) and min(exited,default=0)>=0
        for t in rs:
            good=t['status']=='complete' and t['drops']=='1' and t['pending']=='0' and max(float(t[k]) for k in ('pinch_ms','feed_ms','startup_ms'))<10
            assert good==bool(int(t['clean']))
        mx=max(s['peak'],float(rs[0]['settle_mm']))
        s.update(batch=tag,over025=int(mx>.25),maxover=mx,pass025=int(mx<=.25 and s['passed']),timeout=s['stop']-s['stall'],
          press=int(s['pinch'] or s['feed']),first_two=int(sum(int(t['clean']) for t in rs[:2])==2),
          n_partial=sum(empty(t) and location(t)=='partial' for t in rs),
          n_above=sum(empty(t) and float(t['y'])<-30 and location(t)!='partial' for t in rs))
        out.append(s)
    assert not matrix,(tag,len(matrix))
    return out
def estimates(rows,keys='batch case us design'):
    result=[]
    for key,g in group(rows,*keys.split()).items():
        values=total(g)
        values.update({k:sum(s[k] for s in g) for k in 'over025 pass025 timeout press first_two n_partial n_above'.split()})
        values['maxover']=max(s['maxover'] for s in g)
        result.append(dict(zip(keys.split(),key),**values))
    return result
def blocked():
    detail=[];counts=[]
    for (law,sig),rs in group(records('diagnosis'),'case','signature').items():
        for j,r in enumerate(rs):
            if not empty(r):continue
            prev=rs[j-1]
            same=bool(j and empty(prev) and prev['lead']==r['lead'] and abs(float(prev['y'])-float(r['y']))<1)
            detail.append(dict(case=law,pill=r['pill'],seed=r['seed'],turn=r['turn'],lead=r['lead'],site=location(r),
              resistance=dominant(r),range_under_1=int(float(r['dy'])<1),repeated=int(same),
              **{k:v for k,v in r.items() if k in ['x','y','z','nose','overlip','yaw','pitch','dy','dz','advance','closure_s'] or k.startswith(('contact_','resist_'))}))
    for (law,site),g in group(detail,'case','site').items():
        counts.append(dict(case=law,site=site,n=len(g),repeated=sum(t['repeated'] for t in g),quiet=sum(t['range_under_1'] for t in g),
             yaw_over_45=sum(float(t['yaw'])>45 for t in g),**{k:sum(t['resistance']==k for t in g) for k in ('roof','throat','pair')}))
    return detail,counts
def solitary():
    out=[]
    for tag,n,names in [('solo',60,20),('trough',60,len(PANEL)),('repeat',48,10),('lift',4,90),('mirror',4,90),('vtrial',60,len(FAST+SLOW)),('vextra',48,len(FAST+SLOW))]:
        rs=records(tag)
        assert len(rs)==n*names,(tag,len(rs),n*names)
        assert len(group(rs,'design','pill','angle','x'))==n*names
        poses=[]
        for (name,),g in group(rs,'design').items():
            assert len(g)==n
            poses.append(set((r['angle'],r['x'],r['pill']) for r in g))
        assert all(x==poses[0] for x in poses)
        for r in rs:
            assert float(r['init_mm'])<1e-6
            v=lambda key:float(r[key])
            seated=int(r['seated'])
            out.append(dict(batch=tag,design=r['design'],us=v('us'),pill=r['pill'],drum=r['drum'],angle=v('angle'),x=v('x'),
                start10=int(v('yaw0')<=10),toe=int(v('toe_time')>=0),yaw=v('toe_yaw'),
                toe10=int(0<=v('toe_yaw')<=10),toe15=int(0<=v('toe_yaw')<=15),
                lip=int(v('lip_time')>=0),lip10=int(0<=v('lip_yaw')<=10),seated=seated,
                peak=v('peak_mm'),over025=int(v('peak_mm')>.25),feed=int(v('feed_ms')>=10),
                pass025=int(seated and v('peak_mm')<=.25 and v('feed_ms')<10)))
    return out
def summarize_solo(seq,keys='batch design'):
    out=[]
    for k,rs in group(seq,*keys.split()).items():
        med=[r['yaw'] for r in rs if r['toe']]
        out.append(dict(zip(keys.split(),k),starts=len(rs),**{f:sum(r[f] for r in rs) for f in
           'start10 toe toe10 toe15 lip lip10 seated over025 feed pass025'.split()},median_yaw=round(np.median(med),2) if med else None,maxover=max(r['peak'] for r in rs)))
    return out
def differences(b):
    out=[]
    for ref,case in [('reference',k) for k in D[1:]]+[('locked','mm44'),('locked','mm28'),('mm28','mm60'),('mm28','mm72')]:
        a,c=[select(b,batch='confirm',design=k) for k in (ref,case)]
        for metric in ('passed','repeat','stop','feed','first_aligned','pass025'):
            out.append(dict(reference=ref,design=case,**paired(a,c,metric)))
    extra=width_runs(b)
    for ref,case in [('vslow3','vslow15'),('vslow8','vslow15'),('vslow3','vslow8'),('fixed_flush15','vslow15'),('reference','vslow15')]:
        x,y=[select(extra,design=k) for k in (ref,case)]
        for metric in ('passed','repeat','stop','feed','first_aligned','pass025'):
            out.append(dict(reference=ref,design=case,**paired(x,y,metric)))
    return out
def width_runs(b):
    extra=[r for r in b if (r['batch'] in ('vcheck','widths') and r['design'] in WIDTHS) or
           r['batch']=='fixed' or (r['batch']=='confirm' and r['design']=='reference')]
    assert len(extra)==360 and all(len(g)==72 for g in group(extra,'design').values())
    return extra
def sensitivity(b):
    s={p['signature'] for p in SUB}
    rows=[r for r in b if r['signature'] in s and r['design'] in NAMES]
    out=estimates(rows)
    for x in out:
        test=select(rows,batch=x['batch'],us=x['us'],design=x['design'])
        ref=select(rows,batch='confirm',design=x['design'])
        delta=paired(ref,test,'passed')
        x['flips']=delta['up']+delta['down']
    return out
def transfer():
    # The three panels share pile signatures. The nominal moving arm spans two files.
    rows=[]
    for tag in ['fixed','vcheck','widths','quiet','finer']:
        for t in records(tag):
            if t['design'] not in PAIR:continue
            arm=tag if tag in ('quiet','finer') else 'main'
            ident=t['exited']==t['seat'] and t['seat']!='-1'
            rows.append(dict(panel=arm,design=t['design'],pill=t['pill'],seed=t['seed'],drum=t['drum'],turn=t['turn'],
                status=t['status'],clean=int(t['clean']),seat=t['seat'],exited=t['exited'],seat_deg=t['seat_deg'],
                seated_exit10=int(ident and 0<=float(t['seat_deg'])<=10 and int(t['clean'])),
                empty=int(empty(t)),partial=int(empty(t) and location(t)=='partial'),
                lead=t['lead'],x=t['x'],y=t['y'],z=t['z'],overlip=t['overlip'],yaw=t['yaw'],pitch=t['pitch'],
                range_mm=t['dy'],resistance=dominant(t) if t['status']=='complete' else '',
                **{k:v for k,v in t.items() if k.startswith('resist_')}))
    totals=[]
    for (arm,name),rr in group(rows,'panel','design').items():
        sequences=group(rr,'pill','seed')
        assert len(sequences)==72
        totals.append(dict(panel=arm,design=name,starts=len(sequences),commands=len(rr),
          passed=sum(sum(t['clean'] for t in g)==5 for g in sequences.values()),
          stalled=sum(t['status']=='stall' for t in rr),
          **{k:sum(t[k] for t in rr) for k in ['clean','seated_exit10','empty','partial']},
          h24_misses=sum(t['empty'] for t in rr if t['drum']=='H24'),
          partial_throat=sum(t['partial'] and t['resistance']=='throat' for t in rr),
          missed_piles=sum(any(t['empty'] for t in g) for g in sequences.values())))
    assert len(totals)==6
    return rows,totals
def main():
    stamp0=stamp()
    folder=ROOT/'analysis'
    folder.mkdir(exist_ok=True)
    check(next((ROOT/'results').glob('diagnosis*.csv')))
    a=[r for tag in panel() for r in checked(tag)]
    assert not sum(r['pending'] for r in a)
    s=solitary()
    print('Bottle starts, turns, solo tests',len(a),sum(r['turns'] for r in a),len(s))
    print('Multis',sum(r['multi'] for r in a))
    detail,counts=blocked()
    log,totals=transfer()
    geom=[dict(design=name,**asdict(cases[name])) for name in sorted({r['design'] for r in a+s if r['design'] in cases})]
    for key,items in dict(bottle=a,transfer=log,controls=totals,width_test=estimates(width_runs(a),'design'),width_sizes=estimates(width_runs(a),'design drum'),performance=estimates(a),by_size=estimates(a,'batch case us design drum'),paired=differences(a),numerics=sensitivity(a),
      misses=detail,sites=counts,isolated=summarize_solo(s),diameters=summarize_solo(s,'batch design drum'),parameters=geom).items():
        dump(f'{key}_{stamp0}.csv',items)
    print('Saved',stamp0)
if __name__=='__main__':main()
