"""Extra contact checks at 5 microseconds and proposed proxy endpoints."""
from calibration_261230_1114 import *
if __name__=='__main__':
    rows=[]
    for step in (50,25,12.5,5):
        for e in ([.4,.65,.70,.90] if step==5 else [.70]):
            for a in [90,0,1,5]:rows.append(bench(Setting(us=step,rebound=e),'impact',a))
        for w in [.31,.43]:rows.append(bench(Setting(us=step,wall=w),'slide'))
        for r in [.004,.008,.013]:rows.append(bench(Setting(us=step,roll=r),'rolling'))
    dest=ROOT/'results'/f'targets_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(dest,len(rows))
