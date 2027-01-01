"""Assemble and independently rebuild the frozen capsule benchmark from a temporary extraction."""
import csv,json,os,re,subprocess,tempfile,sys,zipfile
from pathlib import Path
from datetime import datetime
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
M=Path(sys.executable)
PY=ROOT.parent/'Isetta_261216_1203'/'.venv'/'bin'/'python'
tag=datetime.now().strftime('%y%m%d_%H%M')
dest=ROOT/f'capsule_benchmark_{tag}.zip'
paths=['README_261230_0201.md','feed_mechanisms_261230_0200.pdf','analysis/*_261230_0158.*','analysis/sequences_261230_0200.csv',
       'source/*.py','checks/config_261229_1649.json','refs/*','diagrams/*','interlock/*','groove/*','disc/*.*',
       'disc/run_261230_0140/config_261230_0140.json','disc/run_261230_0143/*.json','disc/run_261230_0143/*.csv',
       'disc/roof_261230_0146/*.json','disc/roof_261230_0146/*.csv','movie/*.*','movie/poses_jp38_s6204_261230_0137/*',
       'rotary/*.*','rotary/runs_261230_0144/*']
for folder in ('challenge_261230_0144','flat_261230_0145','floating_261230_0155','fresh_261230_0137','grip_261230_0147',
               'hoist_261230_0136','hood_261230_0147','long_261230_0148','pulse_261230_0154','rail_261230_0142',
               'refine_261230_0146','replicate_261230_0156','resolution_261230_0148','retry_261230_0142','screen_261230_0134',
               'stops_261230_0135','taller_261230_0148','transfer_261230_0143','tube_261230_0140'):
    paths.extend(['results/'+folder+'/cycles*.csv','results/'+folder+'/config*.json'])
exclude={'brief_261230_0155.py','score_261229_2331.py','groove_counts_261230_0144.csv','disk_view_261230_0141.py',
         'metering_disc_261230_0142.pdf','metering_disc_261230_0142.png','hoist_poses_261230_0137.json','trace_hoist_261230_0137.py'}
chosen=set()
for pattern in paths:
    found=[x for x in ROOT.glob(pattern) if x.is_file() and not x.name.startswith('.') and x.name not in exclude]
    assert found,pattern
    for path in found:
        name=path.relative_to(ROOT)
        assert not re.search(r'(blind|claude|earlier|traces|__pycache__)',str(name),re.I)
        assert not name.name.startswith('partial') or name.parts[0]=='rotary'
        assert path.stat().st_size>0 and not path.is_symlink()
        chosen.add(name)
print('Selected',len(chosen),Counter(p.parts[0] for p in chosen))
def links(base):
    count=0
    for p in chosen:
        if p.suffix!='.md':continue
        for ref in re.findall(r'\]\(([^)]+)\)',(base/p).read_text()):
            if ref.startswith(('https:','http:','#')):continue
            resolved=((base/p).parent/ref).resolve().relative_to(base)
            assert resolved in chosen and (base/resolved).is_file(),(p,ref)
            count+=1
    return count

print('Local links',links(ROOT))
with tempfile.TemporaryDirectory(dir=ROOT/'checks',prefix='verify_') as tmp:
    temp=Path(tmp)/dest.name
    with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in sorted(chosen):z.write(ROOT/p,Path(dest.stem)/p)
    with zipfile.ZipFile(temp) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(chosen)
        z.extractall(tmp)
    base=Path(tmp)/dest.stem
    assert all((base/p).read_bytes()==(ROOT/p).read_bytes() for p in chosen)
    links(base)
    def run(py,*args):
        v=subprocess.run([str(py),*args],cwd=base,check=True,stdout=subprocess.PIPE,text=True)
        print(args[0],'ok')
        return v.stdout
    run(M,'source/summary_261230_0148.py')
    run(M,'source/sequence_check_261230_0200.py')
    run(M,'movie/check_261230_0138.py','movie/poses_jp38_s6204_261230_0137')
    run(M,'rotary/check_261230_0141.py','rotary/runs_261230_0144')
    run(M,'-c',"import sys;sys.path.insert(0,'source');from replicate_261230_0156 import *;assert len(FRESH)==6")
    run(M,'disc/checks_261230_0141.py','run_261230_0143')
    run(M,'disc/roof_checks_261230_0145.py','roof_261230_0146')
    run(PY,'source/brief_261230_0159.py')
    for folder in ['analysis','disc']:
        for path in (base/folder).glob('*'):
            if path.relative_to(base) in chosen or path.suffix not in ('.json','.csv'):continue
            pattern=re.sub('_[0-9]{6}_[0-9]{4}\\.','_*.',path.name)
            original,=[file for file in (ROOT/folder).glob(pattern) if file.relative_to(ROOT) in chosen]
            assert original.read_bytes()==path.read_bytes(),(original,path)
            print('Data match',original.name)
    report,=[f for f in base.glob('*.pdf') if f.name!='feed_mechanisms_261230_0200.pdf']
    for i in range(1,7):
        f=base/f'p{i}'
        subprocess.run(['pdftoppm','-scale-to','912','-f',str(i),'-l',str(i),'-png','-singlefile',str(report),str(f)],check=True)
        assert f.with_suffix('.png').read_bytes()==(ROOT/'checks'/'proof_261230_0200'/f'page{i}_261230_0200.png').read_bytes(),i
    print('Six reproduced pages match inspected pages')
    assert not dest.exists()
    temp.rename(dest)
print(dest,dest.stat().st_size)
