"""Create a clean archive and replay the numerical checks from that archive."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import re,sys,zipfile,subprocess
root=Path(__file__).resolve().parents[1]
stamp=datetime.now().strftime('%y%m%d_%H%M')
files=[root/'study_notes_261231_0035.md',root/'inlet_report_261231_0035.pdf',root/'observations_261231_0035.csv',root/'data/quiet_261230_1552.csv']
for folder in ('geometry','input','check','replay','source','results','analysis'):
    files.extend(p for p in (root/folder).iterdir() if p.is_file() and not p.name.startswith('.'))
z=root/f'inlet_study_{stamp}.zip'
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
    for p in sorted(files):out.write(p,root.name/p.relative_to(root))
with TemporaryDirectory() as tmp:
    with zipfile.ZipFile(z) as a:
        assert a.testzip() is None
        a.extractall(tmp)
    folder=Path(tmp)/root.name
    count=0
    for p in folder.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]*)\)',p.read_text()):
            if link.startswith(('http','#')):continue
            assert (p.parent/link).is_file(),(link,p)
            count+=1
    print(z,len(files),'files',count,'links',flush=True)
    (folder/'analysis').rename(folder/'prior')
    for f in folder.glob('*.pdf'):f.unlink()
    for sc in ['check/reproduce_261231_0034.py','source/analyze_261231_0030.py','source/report_261231_0031.py']:
        subprocess.run([sys.executable,'-B',sc],cwd=folder,check=True)
    tables=sorted((folder/'prior').glob('*.csv'))
    for p in tables:
        target,=(folder/'analysis').glob(p.name[:-15]+'*.csv')
        assert target.read_bytes()==p.read_bytes(),p
    print('verified all',len(tables),'tables and rebuilt report')
