"""Check the portable dispenser study. Pass --write only after generation has finished."""
from __future__ import annotations
import argparse
import ast
import csv
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

ROOT = Path(__file__).resolve().parent
STAGE = ROOT.parent / 'staging_261231_1226'
# Counts in this study are settings, starting layouts per setting, and requested commands.
BATCHES = {
    'sections': (2,24,8), 'refined': (4,24,8),
    'phase': (4,48,8), 'tooth': (27,6,8), 'isolated': (85,24,1), 'offset': (20,6,8),
    'pulse': (54,6,8), 'rerank': (4,48,8), 'fresh': (7,72,8), 'spacing': (4,48,8),
    'micro': (4,12,8), 'soft': (4,12,8), 'separate': (1,120,8),
    'shapes': (414,12,1), 'profilepile': (17,6,6), 'profilecheck': (5,24,8),
    'common': (3,24,8), 'combined': (3,24,8), 'curves': (2,24,8), 'hopper': (24,12,5), 'hoppercheck': (4,24,8),
}
STAMPED = re.compile(r'(.+)_(\d{6}_\d{4})\.(\w+)$')
SKIP = re.compile('proof|decode|draft|excluded|^test|^sample|^check_|^hero_still|^preview', re.I)
HEADERS = ['measure_261231_1227.hpp', 'feed_contacts_261230_1531.hpp']

def newest(folder, extensions):
    versions = {}
    for p in sorted(folder.iterdir()):
        m = STAMPED.fullmatch(p.name)
        if m and p.suffix in extensions.split() and p.is_file():
            if not SKIP.search(p.name) or (folder == ROOT/'video' and p.name.startswith('preview_') and p.suffix == '.gif'):
                versions[m[1], p.suffix] = p
    return set(versions.values())

def modules(folder, entrypoints):
    """Follow local imports without executing the solver, diagnostics, or renderers."""
    lookup = {p.stem:p for p in folder.glob('*.py')}
    seen, todo = set(), list(entrypoints)
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
            if isinstance(node, ast.ImportFrom):
                todo.extend([lookup[node.module]] if node.module in lookup else [])
            if isinstance(node, ast.Import):
                todo.extend(lookup[n.name] for n in node.names if n.name in lookup)
    return seen

def manifest():
    files = newest(ROOT, '.md .html') | {Path(__file__).resolve()}
    for folder, extensions in {
        'input': '.json .md .csv',
        'analysis': '.md .csv .py .png .pdf .html',
        'analysis/geometry': '.md .csv .py .png .pdf',
        'diagnosis': '.md .csv .py',
        'starvation': '.md .csv .py .png .pdf',
        'video': '.npz .csv .gif .mp4 .png',
        'loaded_video': '.md .npz .mp4 .png .py',
        'showcase': '.md .npz .mp4 .png .py',
        'showcase/hero': '.md .mp4 .py',
        'visual': '.gif .png .mp4 .py',
    }.items():
        files |= newest(ROOT/folder, extensions)
    files.discard(ROOT/'showcase/hero/plate_261231_1448.py')  # Superseded by grade.
    files |= {ROOT/'input/isolated_checks_261231_1447.py', STAGE/'results/extras_261231_1232.csv',
              ROOT/'showcase/hero/hero_still159_261231_1449.png'}
    files |= newest(STAGE/'input', '.json')
    for base, main in [(ROOT,'orbits_261231_1433.cpp'), (STAGE,'validation_261231_1232.cpp')]:
        source = base/'source'
        entry = {source/'families_261231_1232.py'}
        if base == ROOT:
            entry |= {p for p in newest(source, '.py') if STAMPED.fullmatch(p.name)[2] >= '261231_1430'}
        files |= modules(source, entry) | {source/name for name in HEADERS+[main]}
    return files | {p for p in newest(ROOT/'results', '.csv') if STAMPED.fullmatch(p.name)[1] in BATCHES}

def batch_check(path, settings, layouts, commands):
    groups = {}
    with path.open(newline='') as f:
        for r in csv.DictReader(f):
            if None in r or None in r.values() or r['cycles'] != str(commands):
                return 'unexpected or truncated row'
            series = groups.setdefault((r['design'],r['signature']), [])
            if (series and series[-1] != 'complete') or r['turn'] != str(len(series)+1):
                return 'invalid command order'
            series.append(r['status'])
    if len(groups) != settings*layouts:
        return f'{len(groups)}/{settings*layouts} starts'
    if len({a for a,b in groups}) != settings or len({b for a,b in groups}) != layouts:
        return 'unmatched starts'
    if any(len(s)>commands or not (s[-1]=='stall' or (s[-1]=='complete' and len(s)==commands))
           for s in groups.values()):
        return 'incomplete command sequence'

class Links(HTMLParser):
    def __init__(self, p):
        super().__init__()
        self.urls = []
        data = p.read_text()
        self.feed(data)
        if p.suffix == '.md':
            self.urls.extend(re.findall(r'\]\(\s*<?([^\s)>]+)', data))

    def handle_starttag(self, tag, attrs):
        self.urls.extend(v for k,v in attrs if k in ('href','poster','src') and v)

def validate(files):
    errors, links = [], 0
    for p in sorted(files):
        if not p.is_file() or p.stat().st_size == 0 or p.resolve() != p:
            errors.append(f'Missing, empty, or symbolic link: {p}')
        elif p.suffix in ('.html','.md'):
            for url in Links(p).urls:
                u = urlsplit(url)
                if u.scheme in ('https','http','mailto','data') or not u.path:
                    continue
                links += 1
                target = Path(unquote(u.path))
                if u.scheme or target.is_absolute() or (p.parent/target).resolve() not in files:
                    errors.append(f'{p.name} links outside the package: {url}')
    for tag, expected in BATCHES.items():
        paths = sorted((ROOT/'results').glob(tag+'_2*.csv'))
        if len(paths) != 1 or paths[0] not in files:
            errors.append(f'{tag} requires one result CSV, found {len(paths)}')
        elif issue := batch_check(paths[0], *expected):
            errors.append(f'{tag}: {issue}')
    for folder, patterns in [(ROOT, ['*.html','findings_*.md','reproduce_*.md']),
                             (ROOT/'analysis',['evidence_*.md','loaded_shapes_*.csv','shape_starts_*.csv',
                                               'paired_shapes_*.csv','all_shapes_*.csv','matched_factors_*.csv',
                                               'reversal_totals_*.csv','reversal_stalls_*.csv','reversal_*.png'])]:
        for pattern in patterns:
            if not any(p.parent == folder and p.match(pattern) for p in files):
                errors.append(f'Expected {folder.name}/{pattern}')
    print(f'{len(files)} files, {sum(p.stat().st_size for p in files if p.is_file())/1e6:.1f} MB, {links} local links')
    if errors:
        raise SystemExit('\n'.join(errors))

def package(files):
    output = ROOT / f'dispenser_study_{datetime.now():%y%m%d_%H%M}.zip'
    stored = {'.mp4','.gif','.npz','.png','.pdf'}
    snapshot = {p:(p.stat().st_size,p.stat().st_mtime_ns) for p in files}
    with output.open('xb') as dest:
        try:
            with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
                for p in sorted(files):
                    z.write(p,p.relative_to(ROOT.parent),compress_type=ZIP_STORED if p.suffix in stored else ZIP_DEFLATED)
            with ZipFile(output) as z:
                if len(z.namelist()) != len(files) or z.testzip() is not None:
                    raise RuntimeError('Archive verification failed')
            if any((p.stat().st_size,p.stat().st_mtime_ns) != snapshot[p] for p in files):
                raise RuntimeError('A source file changed during packaging')
        except BaseException:
            output.unlink()
            raise
    print(f'Verified {output} ({output.stat().st_size/1e6:.1f} MB)')

if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--list',action='store_true',help='Print selected paths')
    args.add_argument('--write',action='store_true',help='Create and verify a new ZIP after all checks pass')
    options = args.parse_args()
    files = manifest()
    if options.list:
        for p in sorted(files):
            print(p.relative_to(ROOT.parent))
    validate(files)
    if options.write:
        package(files)
