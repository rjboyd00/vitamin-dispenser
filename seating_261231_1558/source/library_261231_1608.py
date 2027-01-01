"""Create an offline, searchable video library with one record per solver run."""
from collections import defaultdict,Counter
from pathlib import Path
from html import escape
from datetime import datetime
import csv,sys,json,re,hashlib,shutil
import numpy as np
from scorecards_261231_1606 import ROOT,summarize,assess
from films_261231_1607 import SIZES
STAGES={'control':'Holdout','confirm':'Holdout','finer':'Finer step','screen':'Screen','springs':'Screen','replay':'Replay'}
ARCHIVES='axial_study bridge_study dem_study drum_trials feeding handoff_study inlet_study orient_study product_study pulses shape_study staging stairs vitamin_drum'.split()
def earlier():
    dest=ROOT/'media/history'
    if not dest.exists():
        for kind in ARCHIVES:
            for f in (ROOT.parent).glob(kind+'_2*/**/*.mp4'):
                if any(s.startswith('dispenser_study_') for s in f.parts):continue
                path=dest/f.relative_to(ROOT.parent)
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as out,f.open('rb')as src:shutil.copyfileobj(src,out)
    paths=sorted(dest.rglob('*.mp4'))
    assert len(paths)==57
    out=[]
    for f in paths:
        caption=re.sub(r'_\d{6}_\d{4}$','',f.stem).replace('_',' ').capitalize()
        if any(s.startswith('earlier_') for s in f.parts):caption+=' (earlier edit)'
        out.append(dict(file=str(f.relative_to(ROOT)),stage='Archive',title=caption,arm='Archive',key='',profile='',seed='',turns=[],flags=[],group=re.sub(r'_\d{6}_\d{4}$','',f.relative_to(dest).parts[0]).replace('_',' ').title()))
    return out
def record(f):
    batch=f.parent.name
    p=ROOT/'traces'/batch/(f.name[:-16]+'.npz')
    with np.load(p,allow_pickle=False)as z:
        rows=json.loads(str(z['rows']))
        t=rows[0];tag=t['design'];stage=STAGES[batch]
        assert f.name[:-16]==f"{tag}__{t['seed']}"
        if batch=='replay':
            results=dict(raw=int(len(rows)==8 and all(a['status']=='complete' and a['drops']==1 for a in rows)),passed=0)
            arm='Stock replay'
        else:
            results=summarize(batch,rows)
            arm=tag.split('_')[0].title()+(' · spring' if tag.endswith('_spring')else ' · rigid' if tag.endswith('_fork')else ' · bare')
        flags=[]
        if results['passed']:flags.append('All 8 passed')
        if results['raw']:flags.append('Eight singles')
        for k,label in [('stalled','Stall'),('empty','Empty turn'),('multiple','Multiple exits'),('warning','Force warning'),('overlap','High overlap'),('follower_touch','Follower contact'),('all_flat','Flat on all 8'),('all_held','Held on all 8')]:
            if results.get(k):flags.append(label)
        info=[]
        for r in rows:
            status='Stall' if r['status']=='stall' else 'Empty' if not r['drops'] else 'Multiple' if r['drops']>1 else 'One exit'
            diag=[]
            if batch!='replay':
                s=assess(r)
                if s['good']:status='Pass'
                if not s['flat']:diag.append('No stable seat')
                if s['hit']:diag.append('Follower contact')
                elif s['risky']:diag.append('Clearance below target')
                if max(r['feed_ms'],r['pinch_ms'],r['startup_ms'])>=10:diag.append('Force warning')
                if max(r['peak_mm'],r['settle_mm'])>.25:diag.append('High overlap')
                if s['flat'] and r['seat']!=r['exited']:diag.append('No matching exit')
                if r['pending']:diag.append('Pending exit')
                for flag in diag:
                    if flag not in flags:flags.append(flag)
            info.append([round(r['closure_s'],4),status,', '.join(diag)])
        return dict(file=str(f.relative_to(ROOT)),stage=stage,title=arm,arm=arm,key=f"{stage}-{t['seed']}",profile=t['pill'],seed=t['seed'],
              identity=t['signature'],flags=flags,turns=info,score=results.get('good'),stock=t['stock'],ms=t['us'])
def build(preview=False):
    history=earlier()
    names=['control','confirm','screen','springs','finer','replay']
    data=[]
    for name in names:
        # A preview never mixes interim holdout outcomes with development data.
        if preview and name in ('confirm','control','finer'):continue
        paths=sorted((ROOT/'media'/name).glob('*.mp4'))
        if preview and len(paths)!=SIZES[name]:continue
        if not preview:assert len(paths)==SIZES[name],(name,len(paths))
        data.extend(map(record,paths))
    assert len(data)==len({(x['key'],x['arm'])for x in data})
    data.sort(key=lambda r:(list(['Holdout','Screen','Finer step','Replay']).index(r['stage']),r['seed'],r['arm']!='Stock · bare',r['arm']))
    group=defaultdict(list)
    for x in data:
        if x['stage']!='Replay':group[x['key']].append(x)
    assert all(len({x['identity'] for x in g})==1 for g in group.values())
    if not preview:
        assert all(len(g)==(12 if k.startswith('Screen')else 4)for k,g in group.items())
        assert len(group)==312
    rows=data+history
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    prefix='preview' if preview else 'library'
    html=(ROOT/'source/viewer_261231_1611.html').read_text()
    downloads='' if preview else f'<a href="index_{stamp}.csv" download>Run index</a><a href="playlist_{stamp}.m3u8" download>Playlist</a>'
    html=html.replace('EXPORT_LINKS',downloads).replace('RUN_COUNT',f'{len(data):,}').replace('STUDY_STATUS','Screen preview' if preview else 'Simulation library')
    html=html.replace('DATA_ROWS',json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    with (ROOT/f'{prefix}_{stamp}.html').open('x')as f:f.write(html)
    if not preview:
        with (ROOT/f'playlist_{stamp}.m3u8').open('x')as f:f.write('#EXTM3U\n'+'\n'.join(r['file']for r in rows)+'\n')
        with (ROOT/f'index_{stamp}.csv').open('x',newline='')as f:
            w=csv.writer(f);w.writerow(['Stage','Filename','Condition','Pile','Profile','Turns passing out of 8','Observations'])
            for r in rows:w.writerow([r['stage'],r['file'],r['title'],r['seed'],r['profile'],r.get('score',''),' | '.join(r['flags'])])
    print(stamp,Counter(r['stage'] for r in rows))
if __name__=='__main__':build('--preview' in sys.argv)
