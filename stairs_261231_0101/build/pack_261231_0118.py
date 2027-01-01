from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from tempfile import TemporaryDirectory
import subprocess,sys, re
r=Path.cwd()
archive=r/'stairs_evidence_261231_0118.zip'
with ZipFile(archive,'x',ZIP_DEFLATED,compresslevel=6) as z:
    for f in sorted(r.rglob('*')):
        rel=f.relative_to(r)
        if not f.is_file() or f.suffix not in ('.csv','.py','.md','.pdf','.cpp','.hpp','.png','.mp4','.npz','.json'): continue
        if any(p in rel.parts for p in ('build','drafts','__pycache__')) or f.name.startswith(('draft_', 'report_261231_0114','staircase_report_261231_0116')):continue
        z.write(f,Path(r.name)/rel)
with ZipFile(archive) as z, TemporaryDirectory() as folder:
    assert not z.testzip()
    print('archive',archive,len(z.namelist()),archive.stat().st_size,flush=True)
    z.extractall(folder)
    cwd=Path(folder)/r.name
    for f in cwd.rglob('*.md'):
        for path in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if not path.startswith('http') and not (f.parent/path).is_file(): print('missing relative link',path)
    subprocess.run([sys.executable,'-B','source/reproduce_261231_0117.py'],cwd=cwd,check=True)
    subprocess.run([sys.executable,'-B','-c',"from results_261231_0113 import *; archive();print('checked sensitivity',len(condition()));print('main scores',[x['passed'] for x in totals(rows('verify'))])"],cwd=cwd,env={**__import__('os').environ,'PYTHONPATH':'source'},check=True)
