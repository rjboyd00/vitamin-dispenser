from pathlib import Path
import tempfile,sys,subprocess,zipfile,re,ast
from datetime import datetime
root=Path(__file__).resolve().parents[1]
files=set()
for glob in ['source/*.py','figures/*','checks/layout*.json','checks/reruns*.json','checks/config*.json','incident/*','movie/*','movie/traces*/*','model/*','notes/*','refs/*','tables_261230_0039/*','results/*/*','start_here_261230_0040.md','capsule_alignment_261230_0039.pdf']:
    files.update(p for p in root.glob(glob) if p.is_file() and not p.name.startswith('.') and p.name!='blocked_drum_261230_0031.png' and not p.name.startswith('palette_'))
out=root/datetime.now().strftime('alignment_study_%y%m%d_%H%M.zip')
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,p.relative_to(root))
print(out,len(files),out.stat().st_size,flush=True)
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        z.extractall(d)
    for f in tmp.rglob('*.py'):ast.parse(f.read_text())
    for f in tmp.rglob('*.md'):
        for u in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            assert u.startswith('https://') or (f.parent/u).is_file(),(f,u)
    ref=tmp/'prev'
    (tmp/'tables_261230_0039').rename(ref)
    def run(*args):
        subprocess.run(args,cwd=tmp,check=True)
    run(sys.executable,'source/analyze_261230_0032.py')
    b=next(tmp.glob('tables_*'))
    assert len(list(b.glob('*csv')))==7
    for p in b.glob('*csv'):
        assert next(ref.glob(p.name[:-16]+'*csv')).read_bytes()==p.read_bytes()
    run(sys.executable,'movie/check_replay_261230_0034.py','movie/traces_261230_0035')
    run(sys.executable,'source/verify_261230_0035.py')
    run(sys.argv[1],'source/report_261230_0033.py')
    print('Extracted source rebuilt all tables exactly and passed verification.')
