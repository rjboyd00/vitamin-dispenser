"""Pair the two integration steps by launch and sensor draws, without pooling."""
from readout_270101_1613 import read, panel, metrics, val, summary, differences, HERE, csv

def save(name, rows):
    with (HERE/(name+'_270101_1629.csv')).open('x', newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    base=panel(read('screen')+read('repeat'),801)
    fine=panel(read('fine')+read('complete'),801)
    flips=[]
    for arm,rows in fine.items():
        pairs=[]
        for (case,load,rep,us),b in rows.items():
            assert us==31.25
            a=base[arm][case,load,rep,62.5]
            assert all(a[f]==b[f] for f in 'shape seed launch pose signals stress out_y out_z dx dz left_bias right_bias delay'.split())
            pairs.append((metrics(a),metrics(b)))
        for ep in pairs[0][0]:
            n=sum(a[ep] for a,b in pairs)
            m=sum(b[ep] for a,b in pairs)
            changed=sum(a[ep]!=b[ep] for a,b in pairs)
            flips.append(dict(arm=arm,endpoint=ep,n=len(pairs),coarse=n,fine=m,changed=changed))
    receiver=read('weighed')
    assert len(receiver)==112
    check=[]
    for label,flag in [('multiple',1),('control',0)]:
        sub=[r for r in receiver if val(r,'archived_multiple')==flag]
        assert all(val(r,'pre_match') and r['archived_n']==r['holes'] for r in sub)
        check.append(dict(selected=label,n=len(sub),below=sum(int(t['below'])>0 for t in sub),
                       accepted=sum(metrics(r)['interlock'] for r in sub),
                       near_unit_and_accepted=sum(val(r,'interlock') and 0.99<float(r['ratio'])<1.01 for r in sub)))
    stats=list(summary('refined',fine))
    for row in stats:
        if row['subset']=='all':print(row['arm'],{k:row[k]for k in 'one screen flat command multi overlap unresolved'.split()})
    for row in check:print(row)
    save('flips',flips)
    save('refined',stats)
    save('contrast',list(differences('refined',fine)))
    save('capture',check)

if __name__=='__main__':
    main()
