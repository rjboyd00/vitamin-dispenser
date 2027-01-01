"""Check the change in starting interference when replacing the faceted capsules with smooth ones."""
import csv,json,sys
from pathlib import Path
from datetime import datetime
from inputs_261230_1110 import ROOT, Transfer, np, mj

def overlap(config, pack):
    trial=Transfer(config,np.array(pack['q_before_offset']),pack['seed'])
    assert np.array_equal(trial.s.q,pack['q'])
    r=pack['diameter']/2
    stem=pack['length']/2-r
    src='type="mesh" mesh="tablet"'
    assert trial.s.xml.count(src)==len(pack['q'])
    xml=trial.s.xml.replace(src,f'type="capsule" size="{r} {stem}"')
    model=mj.MjModel.from_xml_string(xml)
    model.opt.ccd_iterations=trial.m.opt.ccd_iterations
    model.opt.iterations=trial.m.opt.iterations
    d=mj.MjData(model)
    d.qpos[:]=trial.d.qpos
    mj.mj_forward(model,d)
    assert not d.warning.number.any()
    assert np.array_equal(model.geom_bodyid,trial.m.geom_bodyid)
    by_pair=model.geom_bodyid[d.contact.geom].min(axis=1)>=4
    depth=-d.contact.dist
    return dict(design=config['name'],pill=pack['pill'],seed=pack['seed'],
                faceted_mm=trial.initial_overlap,smooth_mm=depth.max(initial=0),
                smooth_pair_mm=depth[by_pair].max(initial=0),smooth_wall_mm=depth[~by_pair].max(initial=0),
                smooth_contacts_gt_50um=np.count_nonzero(depth>.05))

if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    results=[]
    for c in data['configs'].values():
        for p in data['packs']:
            r=overlap(c[p['pill']],p)
            ref=next(row for row in data['baselines'] if row['design']==r['design'] and row['pill']==p['pill'] and row['seed']==p['seed'])
            assert round(r['faceted_mm'],5)==ref['initial_overlap_mm']
            results.append(r)
    for key in list(results[0])[3:]:
        values=[r[key] for r in results]
        print(key,min(values),max(values))
    target=ROOT/'input'/datetime.now().strftime('initial_contact_%y%m%d_%H%M.csv')
    with target.open('x',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)
    print(target)
