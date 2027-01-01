from extend_261230_1445 import *
import tempfile
def inspect(seed,pill,which):
 p,=[p for p in NEW if p['seed']==seed and p['pill']==pill]
 law=replace(finalists()[which],us=12.5,cycles=5)
 with tempfile.NamedTemporaryFile(dir=Path(__file__).resolve().parent) as f:
  rows=run((BASE,p,which,law),f.name)
  saved=list(csv.DictReader((ROOT/'results'/'extended_261230_1447.csv').open()))
  archived=[r for r in saved if r['seed']==str(seed) and r['pill']==pill and r['case']==which]
  assert len(rows)==len(archived)==5
  assert all(all(str(v)==r[k] for k,v in a.items()) for a,r in zip(rows,archived))
  d=np.loadtxt(f.name,delimiter=',')
 config=DATA['configs'][BASE][pill]
 r=config['diameter']/2
 h=config['length']/2-r
 print(seed,pill,which,[row['drops'] for row in rows],flush=True)
 for row in rows:
  window=(d[:,0]<=row['closure_s']) & (d[:,0]>row['closure_s']-.17)
  pos=d[window,2:].reshape(-1,len(p['q']),6)
  ps=pos[-1]
  valid=ps[:,2]>10
  nose=(ps[:,1]+np.abs(ps[:,4])*h+r)
  lead=np.argmax(np.where(valid,nose,-100))
  center=ps[lead,:3]
  a=ps[lead,3:]
  yaw=np.degrees(np.arctan2(abs(a[0]),abs(a[1])))
  drift=np.ptp(pos[:,lead,:3],axis=0)
  print(row['turn'],lead,'center',np.round(center,2),'nose y',round(nose[lead],2),'axis',np.round(a,3),'yaw',round(yaw,1),'range',np.round(drift,2),flush=True)
if __name__=='__main__':
 inspect(120603,'BC1','all_smooth')
 inspect(120607,'BJ1','all_smooth')
 inspect(120606,'BK1','low23')
