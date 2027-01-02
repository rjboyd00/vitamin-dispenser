"""Require enough clearance for a single. Search for doubles all the way down to tangency."""
from readout_270101_1613 import *
import sys
sys.path.insert(0,str(HERE.parent/'v_bounds_270101_1611'))
import bounds_270101_1611 as fit
def screen():
    baseline=list(csv.DictReader((fit.D/'bounds_270101_1611.csv').open()))
    assert len(baseline)==len(fit.lib.cases)
    table=[];results=[]
    for i,v in enumerate(baseline):
        assert int(v['case_id'])==i
        row=dict(case=i,shape=v['shape'],selected=v['in89'],fit_slide=v['slide_both'],fit_drum=v['drum_both'])
        for tag,g in [('25',.25),('10',.10),('01',.01),('00',0.)]:
            fit.G=g
            r=v if g==.25 else fit.make(i)[0]
            for zone in ('cover','slide'):
                row[zone+tag]='|'.join(filter(None,(r[zone+'_pair'],r[zone+'_box'])))
        table.append(row)
    for group,rows in [('thin',read('screen')+read('repeat')),('stress',read('risk'))]:
        for arm,block in by(rows,lambda r:r['arm']).items():
            arch='slide' if arm.startswith('slide')else 'drum'
            prefix='slide' if arch=='slide' else 'cover'
            for tag in ('25','10','01','00'):
                col=prefix+tag
                blocked=[r for r in block if table[int(r['case'])]['fit_'+arch]=='0'or table[int(r['case'])][col]]
                results.append(dict(group=group,arm=arm,pair_gap_mm=int(tag)/100,
                    catalog_witnesses=sum(bool(r[col])for r in table),
                    models=len(set(r['case']for r in block)),blocked_models=len(set(r['case']for r in blocked)),
                    n=len(block),blocked_starts=len(blocked),multiple=sum(int(t['holes'])>1 for t in block),
                    blocked_multiple=sum(int(t['holes'])>1 for t in blocked),
                    passed_multi=sum(int(t['holes'])>1 and val(t,'interlock')for t in block),
                    blocked_passed_multi=sum(int(t['holes'])>1 and val(t,'interlock')for t in blocked)))
    for stem,rows in [('tangency',table),('rejection',results)]:
        with (HERE/f'{stem}_270101_1615.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':screen()

