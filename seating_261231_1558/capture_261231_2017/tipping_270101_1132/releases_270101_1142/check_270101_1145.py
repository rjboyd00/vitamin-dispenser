"""Check every source row and decoded frame, then build a local video index."""
import json, subprocess
from pathlib import Path
import numpy as np
from hashlib import sha256
D=Path(__file__).resolve().parent
ref=D.parents[2]/'discharge_261231_1933'
rows=json.loads((D/'index_270101_1143.json').read_text())
movie='all_releases_270101_1143.mp4'
def frames(name):
    cmd=['ffmpeg','-v','error','-xerror','-threads','1','-i',str(D/name),'-threads','1','-f','framemd5','-']
    lines=subprocess.check_output(cmd).decode().splitlines()
    return [v.split(',')[-1].strip()for v in lines if v and not v.startswith('#')]
combined=[]
checks=[]
for r in rows:
    digests=frames(r['video'])
    assert len(digests)==120 and len(set(digests))>95
    combined+=digests
    for p in r['starts']:
        with np.load(D/p['poses'])as data,np.load(ref/p['archive'])as arc:
            batch=arc['a'][p['row']]
            row,=batch[batch[:,4]==p['arm']]
            assert tuple(row[[0,2,3]])==(p['case'],p['round'],p['seed'])
            assert np.array_equal(data['values'],row[5:]) and len(data['values'])==48
            assert len(data['frames'])==601 and np.isfinite(data['frames']).all()
            assert p['passed']==bool(row[51])
    checks.append(dict(video=r['video'],sha256=sha256((D/r['video']).read_bytes()).hexdigest(),
              decoded_frames=len(digests),distinct=len(set(digests)),matched_trials=len(r['starts'])))
assert len(rows)==21 and frames(movie)==combined
(D/'verification_270101_1145.json').write_text(json.dumps(dict(frames=len(combined),same_frames=True,records=checks),indent=2))
links=[]
for r in rows:
    i=r['number']
    t=r['starts'][0]['exit_ms']
    status=f'{t:.2f} ms' if t else '<strong>Held</strong>'
    links.append(f"""<tr><td><button data-i="{i-1}">{i:02d} &nbsp; {r['title']}</button></td><td>{status}</td><td><a href="{r['video']}">MP4</a></td></tr>""")
html="""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>21 pocket release tests</title><style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;background:#f3f6f6;margin:26px auto;color:#193648;padding:0 18px;max-width:1000px}video{width:100%;display:block;background:#193648;border-radius:12px}h1{letter-spacing:-.04em;margin:.3em 0}h2{font-size:20px}p{max-width:84ch}a,button{color:#006b63}button{cursor:pointer;border:0;background:none;text-align:left;font:inherit;font-weight:550;padding:7px 0}button:hover,a:hover{text-decoration:underline}nav{display:flex;gap:15px;flex-wrap:wrap;align-items:center}table{background:#fff;border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #d6e2e5;padding:6px 12px;text-align:left}strong{color:#aa4315}tr.active{background:#ddf1ed}small{color:#3b6172;font-weight:650;letter-spacing:.07em}#label{margin-right:auto}summary{cursor:pointer}details{margin-top:20px;padding:12px;background:#e7eeef}
</style>
<small>3D SIMULATION &nbsp; / &nbsp; TWO TABLETS AT THE GATE</small>
<h1>How the pocket releases a tablet</h1>
<p>Watch the green triangle in <button data-i="8">test 09</button>. It stays wedged as the floor slides away. In <button data-i="11">test 12</button>, the hinged floor lets the same triangle tip down. The orange follower should stay behind the gate.</p>
<video id="film" src="release09_270101_1143.mp4" controls playsinline preload="auto"></video>
<nav><b id="label">09 · Original starts</b><button id="back">Previous</button><button id="next">Next</button><a href="all_releases_270101_1143.mp4">Watch all 21 · 2 min 6 s</a></nav>
<p>Each row shows one selected start per shape. Tests 01–17 share the same starts, including triangle 6659. Tests 18–21 use fresh starts, including triangle 9013. The diamond and synthetic teardrop cleared every example shown. These examples illustrate mechanisms. They cannot estimate reliability.</p>
<table><thead><tr><th>Choose a test</th><th>Triangle exit</th><th>Clip</th></tr></thead><tbody>__ROWS__</tbody></table>
<details open><summary>Reading the cutaways</summary>
<p>Every clip covers 600 milliseconds of motion at 0.12× speed, followed by a one-second hold on the last sample. The track slopes down 23° to the right. Each view uses its own scale. The top view hides the roof, hold shoe, raised gate, and first tablet after exit. The side view hides the guides and split floor. Overlapping silhouettes alone cannot establish contact.</p>
<p>The first tablet must pass entirely below the dashed line, 5 mm under the floor. Gate closure begins at 240 ms and the floor opens from 300 to 390 ms. The side guides in tests 01–12 and 15 move 0.60 mm per moving side. Test 15 and tests 20–21 also retract the end stop 0.80 mm. The two split floors separate laterally. The last four tests all use the early hold with two moving guides.</p>
<p>These use archived two-piece starts near the pocket, rerun with the original MuJoCo solvers. Transform logging was synchronized to the collision geometry. All 48 outcome fields matched the archived row for each of the 63 replays. The rendered views sample every 6 ms. The original solver step was 0.25 ms. This leaves short contacts between frames. The films do not cover hopper behavior, sensor reliability, damage, or physical tests.</p>
<a href="index_270101_1143.json">Case identifiers, seeds, and outcomes</a> · <a href="verification_270101_1145.json">Verification</a></details>
<script>
const film=document.querySelector('#film'),list=Array.from(document.querySelectorAll('tbody tr'));let i=8;
list[i].classList.add('active');
function show(n){
 list[i].classList.remove('active');i=(n+21)%21;list[i].classList.add('active');
 document.querySelector('#label').textContent=String(i+1).padStart(2,'0')+' · '+(i<17?'Original':'Fresh')+' starts';
 film.src=list[i].querySelector('a').getAttribute('href');film.scrollIntoView({block:'nearest'});film.play().catch(()=>{});
}
document.querySelectorAll('[data-i]').forEach(b=>b.onclick=()=>show(Number(b.dataset.i)));
document.querySelector('#back').onclick=()=>show(i-1);document.querySelector('#next').onclick=()=>show(i+1);
</script></html>""".replace('__ROWS__',''.join(links))
(D/'pockets_270101_1145.html').write_text(html)
print('63 cases checked, 21 movies decoded, and 2520 concatenated frames matched')
