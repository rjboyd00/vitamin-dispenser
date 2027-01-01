"""Build and verify a standalone, offline static pocket screen with Python and Node."""
from pathlib import Path
from datetime import datetime
import csv
import json
import subprocess
import sys
import re

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'source'))
from testset_261229_2334 import CORE, MORE, KIT, DRUMS, geometry, registry, stratified, assigned, fit, pick

def compact(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))

def inputs():
    raw=list(csv.DictReader(next((ROOT/'library').glob('pills_*.csv')).open()))
    rows,valid=registry()
    assert len(rows)==len(raw)==25041 and len(valid)==24091 and KIT==CORE+MORE
    d=geometry(valid)
    eligible=fit(d,KIT)[0]
    core=pick(d,CORE).tolist()
    expanded=assigned(d).tolist()
    expected=[[int(r['row']),a,b,sum(int(yes)<<i for i,yes in enumerate(bits))]
              for r,a,b,bits in zip(valid,core,expanded,eligible)]
    stages={p['pill'][2:]:1 if i<4 else 2 for k,g in stratified().items() for i,p in enumerate(g)}
    data=[[r['id'],r['shape'],r['form'],*[float(r[k]) if r[k] else None for k in ('length','width','thickness')],r['flag'],stages.get(r['id'],0)] for r in raw]
    assert [int(r['row']) for r in rows]==list(range(2,25043))
    return dict(raw=data,keys=KIT,core=CORE,drums={k:DRUMS[k] for k in KIT}),dict(flags=[r['flag'] for r in rows],output=expected)

def build():
    payload,expected=inputs()
    html=(HERE/'layout_261229_2339.html').read_text().replace('/*EMBED*/null',compact(payload))
    script=re.search(r'<script>(.*?)</script>',html,re.S).group(1)
    algorithm=script.split('/* VIEW */')[0]
    checks="""
const assert=require('node:assert/strict'), reference=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
assert.deepEqual(records.map(r=>r.flag),reference.flags);
const observed=catalog.map(r=>[r.row,r.core,r.expanded,r.mask]);
assert.deepEqual(observed,reference.output);
const totals=Object.fromEntries(['core','expanded'].map(k=>[k,catalog.filter(r=>r[k]).length]));
assert.deepEqual(totals,{core:7622,expanded:12889});
assert.equal(catalog.filter(r=>r.stage===1).length,32);
assert.equal(catalog.filter(r=>r.stage===2).length,64);
console.log(JSON.stringify({node:process.version,source_rows:records.length,screened_rows:catalog.length,assignments_tested:2*catalog.length,individual_pocket_checks:catalog.length*KEYS.length,counts:totals,all_equal:true}));
"""
    runner="const {script,algorithm,checks,expected}=JSON.parse(require('node:fs').readFileSync(0,'utf8')); new Function(script);const stub=id=>id==='node:fs'?{readFileSync:()=>JSON.stringify(expected)}:require(id);new Function('require',algorithm+checks)(stub);"
    run=subprocess.run(['node','-e',runner],input=compact(dict(script=script,algorithm=algorithm,checks=checks,expected=expected)),capture_output=True,text=True)
    if run.returncode:raise RuntimeError(run.stderr[-2000:])
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    dest=HERE/f'pocket_explorer_{stamp}.html'
    with dest.open('x') as f:f.write(html)
    with (HERE/f'node_check_{stamp}.json').open('x') as f:json.dump(json.loads(run.stdout),f,indent=2)
    print(dest,run.stdout)
if __name__=='__main__':build()
