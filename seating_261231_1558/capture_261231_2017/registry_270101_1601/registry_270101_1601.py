"""Audit the legacy flow queue without importing its simulator or touching the scheduler."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path
import csv, hashlib, json, shutil, sqlite3, subprocess, time, zlib

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LIB = ROOT / 'library'
FLOW = ROOT / 'flow'
MANIFEST = json.loads((FLOW / 'manifest_261231_1625.json').read_text())
DB = FLOW / 'runs_261231_1625.sqlite'
W = 'worker_261231_1635.py'

def read(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))

def require(test, message):
    if not test:
        raise ValueError(message)

def verify_inputs():
    for file, digest in MANIFEST['sha256'].items():
        require(hashlib.sha256((ROOT / file).read_bytes()).hexdigest() == digest, file)
    cases = read(LIB / 'cases_261231_1610.csv') + read(LIB / 'escapement_cases_261231_1616.csv')
    shapes = read(LIB / 'geometry_261231_1610.csv') + read(LIB / 'escapement_261231_1616.csv')
    require(len(cases)==MANIFEST['cases'] and all(int(r['case_id'])==i for i,r in enumerate(cases)), 'case IDs')
    require(len(set(r['vertex_sha256'] for r in shapes))==len(shapes), 'duplicate vertices')
    require(all(int(r['id'])==j for j,r in enumerate(shapes)), 'shape IDs')
    require(all(shapes[int(r['id'])]['shape']==r['shape'] for r in cases), 'family mismatch')
    key = lambda r:(int(r['id']),round(float(r['mass_g']),8))
    by_key = {key(r):i for i,r in enumerate(cases)}
    require(len(by_key)==len(cases),'nonunique mass assignment')
    # The loader also consumes a crosswalk outside the original manifest.
    pairs = read(LIB / 'crosswalk_261231_1610.csv')
    require(set(map(key,pairs)) == set(map(key,cases[:12623])), 'source mass assignments')
    registry = {}
    for r in pairs:
        if r['origin']=='Korean registry':
            mesh = int(r['mesh_id'])
            require(registry.setdefault(mesh, by_key[key(r)])==by_key[key(r)],'conflicting source IDs')
    require(set(registry)==set(range(12505)), 'missing registry mesh IDs')
    pilot = read(FLOW / 'checkout_261231_1625.csv')
    require(sorted(int(r['case_id']) for r in pilot)==list(range(len(cases))),'checkout IDs')
    for r in pilot:
        i = int(r['case_id'])
        require(r['shape_id']==cases[i]['id'] and int(r['seed'])==80000000+i,'checkout index')
    return cases, shapes, registry, Counter(r['outcome'] for r in pilot)

def process():
    rows = subprocess.check_output(['ps','-ax','-o','pid=,ppid=,command='],text=True).splitlines()
    records = [row.split(None,2) for row in rows if row.strip()]
    pids = {pid for pid,ppid,cmd in records if cmd.endswith(str(FLOW / W))}
    pool = [pid for pid,parent,cmd in records if parent in pids and 'spawn_main' in cmd]
    return len(pids),len(pool)

def capture():
    # Copy just the ID column, three compressed blocks, and small aggregate tables.
    # End the read transaction before computing or opening any output.
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        db.row_factory=sqlite3.Row
        db.execute('pragma query_only=on')
        db.execute('begin')
        hb = dict(db.execute('select * from heartbeat where id=1').fetchone())
        ids = [row[0] for row in db.execute('select id from shots order by id')]
        sums = list(db.execute('select d,data from totals'))
        checks = [db.execute('select data from shots where id=?',(i,)).fetchone()[0]
                  for i in (ids[0],ids[len(ids)//2],ids[-1])] if ids else []
    return hb,ids,sums,checks

def summarize():
    cases, shapes, registry, pilot = verify_inputs()
    m = MANIFEST
    arms, rounds, block = len(m['designs']),m['rounds'],m['block']
    each = len(m['loads'])*block
    require(m['total']==arms*rounds*len(cases)*len(m['loads']) and rounds%block==0,'schedule')
    hb,ids,sums,checks=capture()
    nr,children=process()
    stamp=datetime.now().astimezone()
    require(len(ids)*each==hb['trials'],'heartbeat count')
    extras = read(ROOT / 'discharge_261231_1933' / 'odd_capacity_261231_1935.csv')
    require([int(r['case_id'])for r in extras]==list(range(12717,12773)), 'synthetic case IDs')
    added = sorted(set(r['shape']for r in extras)-set(r['shape']for r in shapes))
    counts=Counter()
    first=Counter()
    armbins=Counter()
    for i in ids:
        q,arm=divmod(i,arms)
        rep,c=divmod(q,len(cases))
        require(0<=rep<rounds//block,'invalid block')
        counts[c]+=1
        armbins[arm]+=1
        if not rep:first[c]+=1
    for d,blob in sums:
        for totals in json.loads(blob):
            require(sum(totals[len(m['events']):])==armbins[d]*block, 'outcome accounting')
    require(len(sums)==len(armbins),'missing totals')
    for blob in checks:
        require(len(zlib.decompress(blob))==each*sum(int(t[-1])for k,t in m['fields']),'corrupt sample')
    geo = lambda i:int(cases[i]['id'])
    represented = set(map(geo,counts))
    first_all = {i for i,v in first.items() if v==arms}
    complete = {i for i,v in counts.items() if v==arms*rounds//block}
    all_ids=defaultdict(set)
    for i,r in enumerate(cases):all_ids[geo(i)].add(i)
    shape_count=Counter(r['shape']for r in shapes)
    seen=Counter(shapes[i]['shape']for i in represented)
    assigned=Counter(r['shape']for r in cases)
    ready=Counter(cases[i]['shape']for i in first_all)
    proxied=sum(r['mass_proxy']=='1'for r in cases)
    total=m['total']
    pace=(total-hb['trials'])/(86400*hb['speed']) if hb['speed'] else None
    forecast=(f'At the recorded mean of {hb["speed"]:.2f} starts per second, the remaining work would take {pace:.0f} days if sustained. Workload and competing jobs vary.' if pace else 'No positive rate available for projection.')
    lines=[
        '# Frozen 3D campaign coverage',
        '',
        f'Snapshot on {stamp:%Y-%m-%d at %H:%M:%S %Z}. The live process table showed {nr} supervisor and {children} pool members. The recorded state was {hb["state"]}, updated {max(0,time.time()-hb["updated"]):.1f} seconds earlier. Disk space available was {shutil.disk_usage(ROOT).free/2**30:.1f} GiB.',
        '',
        f'**{hb["trials"]:,} / {total:,} starts saved ({100*hb["trials"]/total:.3f}%).** This is the legacy 250 microsecond campaign. Its 58 arms cover 7 hoppers, 10 stair fixtures, 13 drum transfers, and 28 integrated drum assemblies. The latest raised V, sliding floor, and their sensor controllers are outside that queue.',
        '',
        forecast,
        '',
        f'Of {len(cases):,} case IDs, {len(counts):,} had a saved block. {len(first_all):,} had the first four starts per load on every arm. {len(complete):,} finished all 24 starts per load and arm. {sum(ids<=complete for ids in all_ids.values()):,} geometries finished all their mass variants. A block holds four starts on each of four loads. Early priority goes to named and previously used models.',
        '',
        f'Unique vertex sets with at least one block totaled {len(represented):,} / {len(shapes):,}, spanning {len(seen)} / {len(shape_count)} families. Of the original registry’s 12,505 mesh IDs, {sum(v in counts for v in registry.values()):,} had a block at the assigned mass. The registry resolves to {len(set(map(geo,registry.values()))):,} distinct geometries because three pairs share vertices. The full catalog has {proxied:,} proxy masses and {len(cases)-len(shapes)} alternate mass assignments.',
        '',
        '| Family | Unique geometries with any block / total | Cases with first four starts on all arms / total |',
        '|---|---:|---:|',
        *[f'| {k} | {seen[k]:,} / {shape_count[k]:,} | {ready[k]:,} / {assigned[k]:,} |' for k in sorted(shape_count)],
        '',
        f'The separate odd-profile study adds {len(extras)} synthetic cases, IDs 12717–12772, including {", ".join(added)}, and additional triangles and diamonds. The frozen campaign excludes these cases. The odd-profile generator has its length along Y and thickness along Z. The main catalog uses length along Z and thickness along Y.',
        '',
        '## Scope of the evidence',
        '',
        f'The separate stock wing solo checkout has all {sum(pilot.values()):,} case IDs once, with {pilot["pass"]:,} full passes and {pilot["numerical"]:,} numerical failures. Exclude these unpaired starts from mechanism rankings. The repeated queue retains summary flags, times, counts, and identity masks. It does not store full trajectories, signals, or force histories.',
        '',
        'For matched reruns, use the case ID for mass and the geometry ID for vertices. These diverge at case 12590. Match the four loads, all initial poses, and the mixed follower order. The launch distributions differ across modules even at identical seeds. Record a shared opening pose and velocity, sensor fault draws, withheld turns, all piece identities, and a common deadline in the new comparison.',
        '',
        f'Checked {len(m["sha256"])} input digests, source geometry and mass assignments, all saved block IDs, aggregate cause counts, and {len(checks)} compressed block lengths. The crosswalk was checked against the case file because it is outside the manifest. Numerical accuracy and hardware performance require separate tests.',
        '',
        'Run the companion Python script with no arguments from its original folder to print a new read-only snapshot.'
    ]
    return '\n'.join(lines)

if __name__=='__main__':
    print(summarize())

