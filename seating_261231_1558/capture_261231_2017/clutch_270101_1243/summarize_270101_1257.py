"""Pair checks and model-cluster bootstrap. Historical outlet, early falls, and leaks stay distinct."""
from pathlib import Path
import csv,gzip
from collections import defaultdict,Counter
import numpy as np
D=Path(__file__).resolve().parent
def read(stem,n):
    p,=D.glob(stem+'_*.csv.gz')
    with gzip.open(p,'rt')as f:rows=list(csv.DictReader(f))
    assert len(rows)==n,(stem,len(rows))
    for r in rows:
        turn=int(r['turn'])>=0
        if r['unresolved']=='False':
            assert turn!=(r['inhibit']=='True')
            if 'lower'in r:assert int(r['lower'])==int(r['extra'])+int(r['exits'])
        if r['success']=='True':assert all(r[k]=='True'for k in ('one','seat','held','target_exited'))
        r['mult']=str(int(r.get('lower',r['exits']))>1)
        r['empty']=str(turn and r['unresolved']=='False' and int(r.get('lower',r['exits']))==0)
        r['applied']=str(float(r['pulses_rev'])>0)
        r['stair_slow']=str(float(r['max_slow_s'])>=.020)
        r['wrong']=str(r.get('counted_one')=='True' and r.get('focal_lower')=='False')
        if r['load']!='mixed':r['wrong']=''
        if 'intact_check'in r:
            assert (r['intact_check']=='True')==(r['strict_broad']=='True'and r['below_stairs']=='False')
        if 'cap'in r and float(r['cap'])>0:assert float(r['peak_drive_Nmm'])<=float(r['cap'])+1e-9
    return rows

def by(rows,*keys):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k] for k in keys)].append(r)
    return d
def totals(rs):
    out=dict(n=len(rs),models=len(by(rs,'case')))
    for k in 'unresolved inhibit empty one counted_one wrong mult early seat success strict_broad intact_check below_stairs low_bed under_end overlap_flag pinch_flag escaped stall unsafe_command phantom_trigger stair_slow applied nominal_flat'.split():
        out[k]=sum(r[k]=='True'for r in rs)if k in rs[0] and rs[0][k]!='' else ''
    out['outside']=sum(int(r['extra'])for r in rs)if 'extra'in rs[0]else ''
    out.update({k:sum(r['location']==k for r in rs) for k in ('rear','stairs','ramp','throat','neck')})
    return out
def paired(a,b,label):
    r={x['seed']:x for x in b}
    assert len(a)==len(b)==len(r)==len(by(a,'seed'))
    for t in a:
        assert all(t[k]==r[t['seed']][k]for k in ('case','load','rep','us','pose','stress','delay','dx','dz','left_bias','right_bias'))
    for k in ('counted_one','success','strict_broad','intact_check','below_stairs','pinch_flag','overlap_flag','inhibit','unresolved'):
        if k not in a[0]:continue
        diffs=defaultdict(list)
        for t in a:diffs[t['case']].append(int(r[t['seed']][k]=='True')-int(t[k]=='True'))
        mat=np.array(list(diffs.values()))
        rng=np.random.default_rng(805823)
        eff=mat.mean(axis=1)
        lo,hi=100*np.percentile(rng.choice(eff,(30000,len(eff))).mean(axis=1),[2.5,97.5])
        yield dict(compare=label,measure=k,n=len(a),models=len(eff),gained=int((mat>0).sum()),lost=int((mat<0).sum()),
              delta_pp=round(mat.mean()*100,2),lower_pp=round(lo,2),upper_pp=round(hi,2))

def save(stem,rows):
    with (D/(stem+'_270101_1257.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    dev=read('development',1656)
    old=read('reaudit',368)
    new=read('confirm',1840)
    mech=read('guarded',1104)
    leak=read('leak',256)
    sens=read('sensitivity',256)
    other=read('shared',864)
    print(sum(map(len,(dev,old,new,mech,leak,sens,other))))
    assert not set(by(new,'seed'))&set(by(old,'seed'))
    assert not set(by(other,'case'))&set(by(new,'case'))
    assert not set(by(other,'seed'))&set(by(new,'seed'))
    rec=[];diff=[];detail=[]
    def tally(name,arm,rs):
        rec.append(dict(panel=name,option=arm,**totals(rs)))
    for lab,panel in [('development',dev),('historic',old),('motion',new),('stairs',mech),('step and noise',sens),('leaks',leak)]:
        for (hardware,arm,us,stress),g in by(panel,'hardware','arm','us','stress').items():
            for mixed in (False,True):
                z=[r for r in g if (r['load']=='mixed')==mixed]
                if not z:continue
                tag=lab+(' mixed' if mixed else '')+f' {us} stress{stress}'
                tally(tag,hardware+' '+arm,z)
                if lab=='stairs':
                    for (i,sh,l),h in by(z,'case','shape','load').items():
                        detail.append(dict(condition=hardware,case=i,shape=sh,load=l,**totals(h)))
    for k,rs in by(mech,'hardware','load').items():tally('by fill '+k[1],k[0],rs)
    for k,rs in by(mech,'hardware','nominal_flat').items():
        tally('flat eligible '+k[1],k[0],[t for t in rs if t['load']!='mixed'])
    for label,sub,a,b in [('drive',new,'Combined raised','Combined medium'),('debounce',new,'Combined medium','Combined confirm'),
                      ('reverse',new,'Combined confirm','Combined confirmed_reverse'),
                      ('support',mech,'Guarded confirm','Center confirm'),('shelf',mech,'Center confirm','Raised confirm')]:
        arm=lambda v:[r for r in sub if r['hardware']+' '+r['arm']==v and r['load']!='mixed']
        diff.extend(paired(arm(a),arm(b),label))
    for j,r in enumerate(other):
        if r['fixed']=='True':assert r['nominal_flat']=='True'
    for label,g in [('all',other)]+[(k[0],z)for k,z in by(other,'insert').items()]:
        pair=by(g,'fixed')
        for k,z in pair.items():
            tally('transfer '+label,'shared' if k[0]=='True' else 'custom',z)
            if label=='all':
                for (i,sh,l),h in by(z,'case','shape','load').items():
                    detail.append(dict(condition=h[0]['hardware'],case=i,shape=sh,load=l,**totals(h)))
        diff.extend(paired(pair['False',],pair['True',],'share '+label))
    save('results',rec);save('paired',diff);save('cases',detail)
if __name__=='__main__':main()
