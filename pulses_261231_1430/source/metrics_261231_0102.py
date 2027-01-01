"""A no-feed is a completed empty turn. Stalls and warnings remain separate."""
from inspect_261231_0018 import *
def fill(rows):
    x=score(rows)
    ms=[r for r in rows if empty(r)]
    trouble=[r for r in ms if int(r['deck_n']) and float(r['tip'])< -20]
    return dict(**x,far=len(trouble),anyfar=int(bool(trouble)),bare=sum(int(t['deck_n'])==0 for t in ms),
       mid=sum(int(t['deck_n'])>0 and -20<=float(t['tip'])< -9 for t in ms),near=sum(int(t['deck_n'])>0 and -9<=float(t['tip'])<0 for t in ms),
       wide=sum(float(t['plan'])>=60 for t in trouble),first9=int(int(rows[0]['n9'])>0),first20=int(int(rows[0]['n20'])>0),
       n9=int(rows[-1]['n9']),n20=int(rows[-1]['n20']),exit=sum(int(t['drops']) for t in rows),
       flags=sum(max(float(t[k]) for k in ('feed_ms','pinch_ms','startup_ms'))>=10 for t in rows))
cols='passed strict clean turns exit miss far anyfar wide bare mid near partial deep recurrent first9 first20 n9 n20 feed pinch press flags stop multi over both ordered'.split()
def tally(seq,keys='design case us'):
    result=[]
    for key,g in group(seq,*keys.split()).items():
        result.append(dict(zip(keys.split(),key),starts=len(g),**{i:sum(r[i] for r in g) for i in cols},peak=round(max(r['maxmm'] for r in g),4)))
    return result
def fills(tag,complete=True):
    g=group(records(tag),'design','signature','case','us')
    return [fill(rows) for rows in g.values() if complete or len(rows)==int(rows[0]['cycles']) or rows[-1]['status'] in ('stall','timeout')]
def show_table(runs):
    keys='design starts passed strict clean far mid near partial first9 press stop over peak'.split()
    print(' '.join(keys))
    for r in sorted(tally(runs),key=lambda r:(r['strict'],-r['both'],r['clean'],-r['far']),reverse=True):
        print(' '.join(str(r[k]) for k in keys))
if __name__=='__main__':
    for tag in sys.argv[1:]: show_table(fills(tag,False))
