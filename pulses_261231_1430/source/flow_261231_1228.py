"""Quantify availability, queue load, and successful transfers separately."""
from stage_261231_1227 import *
from statistics import median
def evaluate(g):
    x=fill(g)
    r,t=g[0],g[-1]
    peak=max(int(u['peak_on']) for u in g)
    visits=int(t['visitors'])
    samples=sum(int(u['samples']) for u in g)
    n=int(r['cycles'])
    assert samples>0 and float(r['initial_mm'])==0
    return dict(**x,raw=int(len(g)==n and all(int(u['drops'])==1 and u['status']=='complete' for u in g)),
                stock=int(r['stock']),peak_on=peak,load=round(sum(int(u['stair_sum']) for u in g)/samples,3),visitors=visits,neck=int(t['cleared']),
                visitors1=int(r['visitors']),first=int(r['on_stair']),first_store=int(r['in_stage']),last=int(t['on_stair']),tail=int(t['in_stage']),
                topped=int(peak>7),allclear=int(t['cleared']==r['stock']),isolated=int(int(t['suspension_ticks'])>=401),
                stagnant=int(any(int(q['empty_suspension']) for q in g)),metered=int(x['passed'] and peak<=7),
                fed=int(visits>int(r['visitors'])),maxhold=round(int(t['suspension_ticks'])*.0025,4),
                noflow=int(int(t['cleared'])==int(r['cleared'])<int(r['stock'])),refill=int(int(t['cleared'])>int(r['cleared'])),
                planned=n,untried=n-len(g),on_sec=round(samples*.0025,4),barequeue=sum(int(u['on_stair'])==0 and empty(u) for u in g))
def runs(tag,partial=False):
    groups=group(records(tag),'design','signature','case','us')
    return [evaluate(g) for g in groups.values() if not partial or len(g)==int(g[0]['cycles']) or g[-1]['status']!='complete']
def summaryflow(records,fields='design'):
    result=[]
    for key,q in group(records,*fields.split()).items():
        row=tally(q,fields)[0]
        for k in ('raw','topped','allclear','isolated','stagnant','metered','fed','refill','noflow','barequeue','untried','planned'):
            row[k]=sum(t[k] for t in q)
        for k in ('peak_on','load','visitors','first','last','first_store','tail','neck'):
            row[k]=round(median(t[k] for t in q),2)
        row['worst']=max(t['peak_on'] for t in q)
        result.append(row)
    return result
def table(tag,partial=True):
    k='design starts raw passed strict metered clean peak_on first_store topped isolated allclear fed press stop over'.split()
    print(*k)
    for a in sorted(summaryflow(runs(tag,partial),'design us case'),key=lambda x:(-x['strict'],-x['passed'],-x['clean'],x['press'])):
        print(*[a[i] for i in k])
if __name__=='__main__':
    for tag in sys.argv[1:]:table(tag)
