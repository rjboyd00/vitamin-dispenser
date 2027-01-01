"""Extract the first loading pause from one matched pack for illustration only."""
from grooves_261230_0140 import QueueTrial, HERE, np, json, csv, datetime, one
from active_261230_0134 import vertices, orientations

class Snapshot(QueueTrial):
    def radial(self):
        r=super().radial()
        v=vertices(self.cfg)@orientations(self.s.q).transpose(0,2,1)+self.s.q[:,None,:3]
        key=self.cfg['groove']
        r['image']=[dict(points=np.round(v[i],5).tolist(), angle=self.axis(i)) for i in np.argsort(self.s.q[:,2])
                    if v[i,:,2].min()<55]
        return r

if __name__=='__main__':
    path=HERE/'groove_config_261230_0142.json'
    configs=json.loads(path.read_text())['configs']
    pill='size00'
    seed=7101
    with (HERE/'groove_cycles_261230_0142.csv').open() as f:
        original={r['groove']:r for r in csv.DictReader(f) if r['pill']==pill and int(r['seed'])==seed and r['turn']=='1'}
    info={}
    for c in configs:
        if c['pill']!=pill:continue
        r,=one((c,seed,1,Snapshot))
        k=c['groove']
        assert all(str(r[field])==value for field,value in original[k].items()),k
        info[k]=dict(config=c,bodies=r['image'])
    assert len(info)==3
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=HERE/f'sections_{stamp}.json'
    with out.open('x') as f:json.dump(info,f)
    print('Verified archive fields for all three illustration replays.',out)
