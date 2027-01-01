from pathlib import Path
import tempfile,subprocess,zipfile,ast,re,sys,json,os
from datetime import datetime
M=Path(sys.executable).absolute()
root=Path(__file__).resolve().parents[1]
payload=[]
for sel in ['start_here_261229_2353.md','methods_261229_2351.md','sources_261229_2311.md','drum_coverage_261229_2352.pdf','library/*.csv','library/*.md','library/*.py','checks/config_261229_1649.json','explorer/*_261229_2347.*','tables_261229_2352/*','results/*/*','source/*.py','refs/*.csv','refs/*.md','refs/normalize*py','incident/*','parts/**/*','chute/*','shortlist_cad/*','coverage_261229_2337/*','bodies_261229_2339/*']:
    for f in root.glob(sel):
        if f.is_file() and f.suffix in ['.json','.csv','.md','.html','.py','.step','.pdf','.npz','.png'] and not f.name.startswith('pair_261229_2332.npz'):
            payload.append(f)
assert len(set(payload))==len(payload)
zipdest=root/datetime.now().strftime('full_study_%y%m%d_%H%M.zip')
with zipfile.ZipFile(zipdest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in sorted(payload):z.write(f,f.relative_to(root))
print(zipdest,len(payload),zipdest.stat().st_size,flush=True)
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    with zipfile.ZipFile(zipdest) as z:
        assert z.testzip() is None
        z.extractall(folder)
    for f in payload:
        assert f.read_bytes()==(folder/f.relative_to(root)).read_bytes()
    for f in folder.rglob('*.py'):
        ast.parse(f.read_text())
    for f in folder.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]*)\)',f.read_text()):
            if not target.startswith(('http','mailto:','#')):
                assert (f.parent/target).is_file(),(f,target)
    print('Sources, markdown links, and all extracted files verified',flush=True)
    def run(script):
        subprocess.run([M,script],check=True,cwd=folder)
    ref=folder/'reference'
    (folder/'tables_261229_2352').rename(ref)
    run('source/evidence_261229_2340.py')
    fresh=next(folder.glob('tables_*'))
    def sizes(path):
        return {f.name[:-16]:f.read_bytes() for f in path.glob('*.csv')}
    assert len(sizes(ref))==10 and sizes(ref)==sizes(fresh)
    print('All 10 outcome tables match byte for byte',flush=True)
    run('source/check_library_261229_2345.py')
    run('explorer/build_explorer_261229_2347.py')
    assert len({f.read_bytes() for f in (folder/'explorer').glob('pocket_explorer*.html')})==1
    print('Standalone browser tool regenerated exactly',flush=True)
    sys.path.insert(0,str(folder/'source'))
    from evidence_261229_2340 import validate
    from tilt_261229_2330 import execute
    from named_261229_2350 import test
    assert test()
    d=validate()
    for tag in ['holdout','shortlist']:
        g=d[tag].groups[0]
        cfg=g['configs'][0]
        key=cfg['pill'],g['seeds'][0],cfg['name']
        (seq,warning),=execute(([cfg],key[1],g['turns']))
        assert not warning
        assert [{k:str(v) for k,v in row.items()} for row in seq]==d[tag].all[key]
        print('Exact solver replay',tag,key,len(seq),'turns',flush=True)
    assert sum(len(t.rows) for t in d.values())==3937
    assert len(set.union(*(t.envelopes for t in d.values())))==249
    print('All checks passed',flush=True)
