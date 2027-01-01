"""One row per arm and condition. Keep numerical errors in the denominator. Match on start and timestep."""
from pathlib import Path
import itertools,collections,csv,gzip
import numpy as np
D=Path(__file__).resolve().parent
def read(pat):
    rows=[]
    for f in sorted(D.glob(pat)):
        with gzip.open(f,'rt') as stream:rows+=list(csv.DictReader(stream))
    return rows
def write(out,name):
    with (D/name).open('x')as f:
        w=csv.DictWriter(f,fieldnames=out[0].keys())
        w.writeheader();w.writerows(out)
def group(rows,fields):
    g=collections.defaultdict(list)
    for x in rows:g[tuple(x[k]for k in fields.split())].append(x)
    return g
def stats(rows):
    ok=[r for r in rows if r['outcome']!='numerical']
    s=dict(n=len(rows),unresolved=len(rows)-len(ok),zero=sum(x['exits']=='0'for x in ok))
    for k in ('one','double','stall','pinch_flag','overlap_flag','success','gate_closed','seat','held'):
        s[k]=sum(r[k]=='True' for r in ok)
    assert s['unresolved']+s['one']+s['double']+s['zero']==s['n']
    s['one_follower_failure']=sum(r['one']=='True'and r['outcome']=='follower'for r in ok)
    s['one_overlap_failure']=sum(r['one']=='True'and r['outcome']=='overlap'for r in ok)
    s['beyond_0p2']=sum(r['beyond']=='1'for r in ok)
    s['multiple_pair_beyond']=sum(r['pair_beyond']=='1'and r['double']=='True'for r in ok)
    s['stack_proxy']=sum(r['stack']=='1'for r in ok)
    return s
def paired(rows,a,b):
    pairs=[]
    for k,g in group(rows,'seed').items():
        m={r['arm']:r for r in g}
        assert len(g)==len(m) and len({r['pose'] for r in g})==1
        pairs.append((m[a],m[b]))
    valid=[(x,y)for x,y in pairs if 'numerical'not in (x['outcome'],y['outcome'])]
    c=collections.Counter((x['double']=='True',y['double']=='True') for x,y in valid)
    return dict(n=len(pairs),resolved_both=len(valid),double_a_only=c[1,0],double_b_only=c[0,1],
             double_both=c[1,1],double_neither=c[0,0],stall_a=sum(x['stall']=='True'for x,y in valid),
             stall_b=sum(y['stall']=='True'for x,y in valid))
def report():
    screen=read('paired_*gz')+read('insert_*gz')
    common=[x for x in screen if x['paired']=='True']
    fresh=read('check_*gz')
    assert len(common)==3312 and len(screen)==3360 and len(fresh)==640
    out=[];pair=[]
    for kind,rs in [('panel',common),('fresh',fresh)]:
        for k,g in group(rs,'us load'+(' case' if kind=='fresh' else '')).items():
            us,l,*i=k
            info=dict(panel=kind,us=us,load=l,model=i[0]if i else '23 models')
            for (arm,),data in group(g,'arm').items():out.append(dict(**info,arm=arm,**stats(data)))
            for a,b in [('stock','spacer'),('spacer','shelf'),('shelf','inside')]:
                pair.append(dict(**info,a=a,b=b,**paired(g,a,b)))
    write(out,'totals_270101_1221.csv')
    write(pair,'pairs_270101_1221.csv')
    g=read('gate_*gz')
    assert len(g)==320
    z=[]
    for (us,l,i,arm),data in group(g,'us load case arm').items():
        valid=[x for x in data if x['outcome']!='numerical']
        for field in ['closed_3','robust_close','possible_close']:
            take=[x for x in valid if x[field]=='True']
            z.append(dict(us=us,load=l,model=i,arm=arm,rule=field,n=len(data),resolved=len(valid),allow=len(take),
                     stalls_total=sum(x['stall']=='True'for x in valid),allowed_stalls=sum(x['stall']=='True'for x in take),
                     allowed_doubles=sum(x['double']=='True'for x in take),allowed_one=sum(x['one']=='True'for x in take),
                     allowed_strict=sum(x['success']=='True'for x in take),allowed_follower=sum(x['outcome']=='follower'for x in take)))
    write(z,'interlock_270101_1221.csv')
if __name__=='__main__':report()
