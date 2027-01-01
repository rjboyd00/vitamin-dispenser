from pathlib import Path
import tempfile, subprocess,zipfile,sys,re,os
base=Path.cwd()
f=base/'reservoir_evidence_261231_1242.zip'
folders=('source','input','check','analysis','results','views','replay','model')
ignore=('report_','advance_','reproduce_','audit_','drive_','results_','size_','interaction_261231_0113','partial_','clearance_')
with zipfile.ZipFile(f,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(base.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(base)
        if len(rel.parts)==1 and p.suffix in ('.md','.pdf'):pass
        elif len(rel.parts)!=2 or rel.parts[0] not in folders:continue
        if p.name.startswith(('proof','draft','.')):continue
        if p.parent.name=='source' and p.name.startswith(ignore):continue
        if p.parent.name=='views' and ('_1229.' in p.name or 'drawings_261231_1228' in p.name):continue
        if p.parent.name=='replay' and '_1234.' in p.name:continue
        if p.parent.name=='model' and p.name.startswith('dispenser_viewer'):continue
        z.write(p,base.name+'/'+str(rel))
with zipfile.ZipFile(f) as z, tempfile.TemporaryDirectory() as d:
    assert z.testzip() is None
    print('archive checked',len(z.namelist()),f.stat().st_size,flush=True)
    z.extractall(d)
    cwd=Path(d)/base.name
    for doc in cwd.rglob('*.md'):
        for path in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if not path.startswith('http') and not (doc.parent/path).exists():print('missing',path)
    subprocess.run([sys.executable,'source/recheck_261231_1237.py'],cwd=cwd,check=True)
    subprocess.run([sys.executable,'source/stats_261231_1235.py'],cwd=cwd,check=True)
    for o in (base/'analysis').glob('*.csv'):
        files=list((cwd/'analysis').glob(o.name[:-15]+'*.csv'))
        assert len(files)==2 and all(t.read_bytes()==o.read_bytes() for t in files), (o,files)
    print('archived tables reproduced')
