"""Record each scheduled check with all three latency-adjusted ray and jaw samples."""
from pathlib import Path
import gzip,csv,json,numpy as np
D=Path(__file__).resolve().parent
with gzip.open(D.parent/'double_stop_270101_1503'/'wing_270101_1512.csv.gz','rt')as f:
 rs=[r for r in csv.DictReader(f)if r['arm']=='sweepV75' and r['load']=='solo']
stops=[r for r in rs if r['inhibit']=='True']
arrived=[r for r in stops if int(r['seen'])>0]
print('solo, inhibited, inhibited with arrival, arrival past first check',len(rs),len(stops),len(arrived),sum(int(r['seen'])>int(r['first']) for r in arrived))
out=[]
for p in sorted(list(D.glob('run_*npz'))+list(D.glob('control*9404*.npz'))):
 a=np.load(p);r=json.loads(str(a['meta']));ev=a['signals'];contacts=json.loads(str(a['contacts']))
 for h in np.flatnonzero(ev[:,5]):
  tick=h*10;j=int(h-int(r['delay']));samples=range(j-2,j+1)
  bits=lambda ix:''.join(str(int(ev[u,ix]))for u in samples)
  rays=' '.join(''.join(s if z>=0 else '-'for s,z in zip('LCR',a['rays'][u*10])) for u in samples)
  data={k:r[k] for k in 'arm case shape rep seed pose'.split()}
  data.update(arrival_ms=int(r['seen'])*10,check_ms=tick,first_sample_ms=(j-2)*10,ray_triplets=rays,reported_beam=bits(2),reported_jaw_closed=bits(4),gap_mm=round(ev[h,1],4),face_tilt_deg=round(a['tilt'][tick],2),top_mm=round(a['zmax'][tick],4),center_ray_mm=round(a['origin'][1,2],4),max_radius_mm=round(a['radius'][tick],4),contacts=' '.join(map(str,contacts[tick])),turn=int(r['turn'])==h)
  out.append(data)
 print(data['arm'],data['case'],data['face_tilt_deg'],rays,bits(2),bits(4),data['contacts'])
 if r['arm']=='sweepV75':assert rays=='-C- -C- -C-'and bits(2)=='111'
with (D/'checks_270101_1537.csv').open('x')as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
