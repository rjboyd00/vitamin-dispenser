"""Nominal necessary side clearance in both registered flat poses at zero yaw."""
from mapping_270101_1440 import *
with (D/'alignment_270101_1441.csv').open()as f:
    work={(r['panel'],int(r['case']),float(r['part'][-3:])/100.)for r in csv.DictReader(f)}
assert len(work)==68
lib=Catalog()
out=[]
for panel,i,toe in sorted(work):
    p=lib.vertices(i).astype(float)
    flip=p*np.array([-1,-1,1])
    row=dict(panel=panel,case=i,shape=lib.rows[i]['shape'],toe=toe)
    for k,t in [('assigned',toe),('shared',3.)]:
        for kind,split in [('bevel',True),('slope',False)]:
            q=Rib(t,split)
            row[k+'_'+kind]=metrics(p,q)[1]
            row[k+'_'+kind+'_reverse']=metrics(flip,q)[1]
    out.append(row)
for k in list(out[0])[4:]:
    print(k,min((r[k],r['case'])for r in out),sum(r[k]<.16-1.e-6 for r in out),[r['case']for r in out if r[k]<0])
with (D/'clearance_270101_1442.csv').open('x')as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
