"""Rebuild the offline three-softgel comparison in this directory.

Use the project environment with MuJoCo 4.2.0, NumPy, the compiled three-body
driver, the extended catalog, and the seven-depth pocket table. The page itself
needs only a browser. Replays are checked against both archived validation rows.
"""
from datetime import datetime
from pathlib import Path
import csv
import gzip
import json
import math

import mujoco as mj
import numpy as np
from tandem_261231_1740 import Tandem

BASE = Path(__file__).resolve().parent
CASE, SEED = 1650, 777000000


def outline(vertices):
    """Monotone chain around the projected vertices. Units are millimeters."""
    points = sorted(set(map(tuple, vertices[:, 1:])))
    def half(sequence):
        h = []
        for y, z in sequence:
            while len(h) >= 2:
                a, b = h[-2]
                c, d = h[-1]
                if (c-a)*(z-b) > (d-b)*(y-a):
                    break
                h.pop()
            h.append((y, z))
        return h[:-1]
    return np.asarray(half(points) + half(reversed(points))).round(4).tolist()


def project(a, frame):
    bodies, nose = [], -np.inf
    for j in range(3):
        pose = frame[5+j*7:12+j*7]
        mat = np.empty(9)
        mj.mju_quat2Mat(mat, pose[3:])
        vertices = a.v @ mat.reshape(3, 3).T + pose[:3]
        if j:
            nose = max(nose, vertices[:, 1].max())
        bodies.append([*pose[1:3].round(4), outline(vertices)])
    return [round(frame[0]*1000), *frame[1:5].round(5), round(nose, 5), bodies]


def replay(revised, row):
    option, angle, shoe, stroke, draw = (
        ('gentle8', 23, .54, 8, .110) if revised else ('reference', 30, .38, 6, .060))
    a = Tandem(CASE, angle=angle, shoe=shoe, grip=.50, track=.30)
    result, trace = a.run(SEED, stroke, draw=draw, record=True)
    assert row['option'] == option and int(row['row']) == a.id
    assert float(row['dt']) == a.dt and float(row['offset']) == 0
    for key, actual in result.items():
        if key != 'frames':
            assert math.isclose(float(row[key]), actual, rel_tol=1e-6, abs_tol=1e-8), (key, actual)
    assert not result['code'] and bool(result['clean']) == revised
    assert np.allclose([a.L, a.W, a.H, a.l, a.w, a.h], [20.8, 8.7, 11.7, 20.11, 8.07, 8.07])
    assert np.array_equal(np.round(1000*trace[:, 0]).astype(int), np.arange(len(trace))*5)
    decision = round(1000*(.08+.03+draw+.020))
    frames = [project(a, r) for r in trace]
    assert abs(frames[decision//5][5]-result['nose_mm']) < .00001
    return dict(angle=angle, stroke=stroke, shoe=shoe, draw=round(1000*draw),
                decision=decision, l=a.l, h=a.h, L=a.L, H=a.H, frames=frames,
                retreat=result['retreat_mm'], passed=1000*result['passage_s'])


def main():
    with gzip.open(BASE/'holdout_261231_1741.csv.gz', 'rt') as f:
        matches = [r for r in csv.DictReader(f) if int(r['case']) == CASE and
                   int(r['seed']) == SEED and r['variant']=='slick' and r['third']=='1']
    assert len(matches)==2
    selection = {r['option']:r for r in matches}
    arms = [replay(False, selection['reference']), replay(True, selection['gentle8'])]
    assert arms[0]['frames'][0] == arms[1]['frames'][0]
    assert [len(a['frames']) for a in arms] == [39, 97]
    html = PAGE.replace('__DATA__', json.dumps(arms, separators=(',', ':'), allow_nan=False))
    path = BASE / datetime.now().strftime('softgel_replay_%y%m%d_%H%M.html')
    with path.open('x', encoding='utf-8') as f:
        f.write(html)
    print(path.name, 'verified both archive rows and', sum(len(a['frames']) for a in arms), 'frames')


PAGE = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How the second softgel affects release</title>
<style>
*{box-sizing:border-box}
:root{--ink:#142f3f;--muted:#4b6270;--line:#d4dfe1;--lead:#007d70;--hold:#a94b17;--shoe:#3265b4;--blade:#775299;--floor:#425c6a}
body{margin:0;background:#f1f5f5;color:var(--ink);font:16px/1.48 system-ui,-apple-system,sans-serif}
main{max-width:1180px;margin:auto;padding:30px 26px 44px}
header{display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:12px;font-weight:750;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
small{font-size:13px}
h1{font-size:clamp(26px,3.6vw,40px);letter-spacing:-.04em;line-height:1.13;margin:14px 0 8px}
p{margin:0}
.lede{font-size:17px;max-width:930px}
.tools,.cards,.legend,.row,.keys{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.tools{margin-top:20px}
.scrub{flex:1 1 180px;accent-color:var(--lead);min-width:90px}
button,select{font:inherit;cursor:pointer;background:white;border:1px solid #b9c9ce;color:var(--ink);padding:7px 12px;border-radius:9px}
button:hover,select:hover{background:#e0edee}
button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #129deb;outline-offset:2px}
#play{min-width:92px;background:var(--ink);color:white;border-color:var(--ink);font-weight:650}
#play:hover{background:#245165}
#timer,.clock,.reading{font-variant-numeric:tabular-nums}
#timer{font-weight:650;font-size:15px;min-width:103px}
#speed{font-size:14px}
.keys{margin:10px 0 16px;gap:6px}
.keys button{font-size:13px;padding:5px 10px}
.keys button.on{color:#005a51;background:#d7efe8;border-color:#86c9bb}
.cards{align-items:stretch;display:grid;grid-template-columns:1fr 1fr;gap:14px}
article{background:white;border:1px solid var(--line);border-radius:15px;overflow:hidden;min-width:0}
.row{justify-content:space-between;gap:6px}
.title{padding:15px 17px 12px}
h2{font-size:19px;letter-spacing:-.025em;margin:0}
.spec,.legend,.clock,.fine,.caption,summary{font-size:14px;color:var(--muted)}
.stage{display:block;width:100%;background:#f9fbfc;border-block:1px solid #e6eded}
.stage text{font-family:system-ui,sans-serif}
.info{padding:13px 17px 16px}
.status{font-weight:730}
.reading{font-size:15px;display:flex;gap:7px;align-items:center}
.swatch{width:10px;height:10px;display:inline-block;border-radius:50%;flex:none;background:currentColor}
.track{height:6px;border-radius:4px;background:linear-gradient(to right,#c2e7dd 0 50%,#f8d6bf 50%);margin:12px 0 6px;position:relative}
.track:before{content:'';background:var(--ink);width:1px;height:14px;position:absolute;left:50%;top:-4px}
.marker{background:currentColor;height:12px;width:12px;border-radius:50%;position:absolute;top:-3px;transform:translateX(-50%);border:1px white solid}
.scale{display:flex;justify-content:space-between;color:var(--muted);font-size:12px}
.result{border-top:1px solid var(--line);margin-top:10px;padding-top:9px;font-size:14px}
.legend{margin:12px 0;gap:6px 18px}
.legend span{display:flex;align-items:center;gap:6px}
.legend i{display:inline-block;background:var(--c);width:13px;height:9px;border-radius:2px}
.caption{max-width:1010px}
details{padding:12px 0;margin-top:12px;border-top:1px solid #c9d6d9}
summary{font-weight:650;cursor:pointer}
details p{font-size:14px;max-width:980px;margin:7px 0}
@media(max-width:790px){main{padding:20px 14px}.cards{grid-template-columns:1fr}.tools{gap:7px}.keys button{padding:5px 7px}.title,.info{padding:12px}.lede{font-size:15px}}
@media(max-width:510px){.scrub{order:5;flex-basis:100%}#speed{margin-left:auto}header{font-size:10px}.spec{font-size:13px}.row{font-size:14px}.reading{font-size:14px}}
</style>
<main>
<header><span>Single-pill dispenser &nbsp; / &nbsp; Case 1650</span><span>3D simulation · Side view</span></header>
<h1>Will the second softgel clear the gate?</h1>
<p class="lede">The shoe pulls the second softgel away from the pocket. In this paired trial, the reference stopped with the gate open. The revised design separated the queue and released one softgel.</p>
<div class="tools">
<button id="play" title="Play from the start or pause the replay">Play</button>
<input id="seek" class="scrub" type="range" min="0" max="480" step="5" value="240" aria-label="Replay time in milliseconds">
<output id="timer"></output>
<select id="speed" aria-label="Playback speed">
<option value=".05">20× slower</option><option value=".1">10× slower</option><option value=".25">4× slower</option><option value="1">Real time</option>
</select>
</div>
<nav class="keys" aria-label="Jump to event">
<button data-t="0">Start</button><button data-t="110">Pull begins</button><button data-t="190">Reference check</button>
<button data-t="240">Revised check</button><button data-t="300">Floor opens</button><button data-t="415">Exit</button>
</nav>
<div class="cards">
<article id="ref">
<div class="title"><div class="row"><h2>Reference</h2><span class="clock"></span></div>
<div class="spec">30° slope · 6 mm pull in 60 ms · 7.64 mm shoe</div></div>
</article>
<article id="rev">
<div class="title"><div class="row"><h2>Revised</h2><span class="clock"></span></div>
<div class="spec">23° slope · 8 mm pull in 110 ms · 10.86 mm shoe</div></div>
</article>
</div>
<div class="legend">
<span><i style="--c:var(--lead)"></i>1 · Lead softgel</span>
<span><i style="--c:#d98c3c"></i>2, 3 · Followers</span>
<span><i style="--c:var(--shoe)"></i>Grip shoe</span>
<span><i style="--c:var(--blade)"></i>Gate</span>
<span><i style="--c:var(--floor)"></i>Sliding floor</span>
</div>
<p class="caption">Both followers must stay at least <b>0.65 mm</b> behind the entrance during the 20 ms before the gate closes. The dashed line marks that limit. The timeline freezes each run at its last recorded pose.</p>
<details><summary>Dimensions, controls, and limits of this comparison</summary>
<p>Both simulations start with three identical rigid 20.11 × 8.07 × 8.07 mm softgel models in the same poses. The pocket is 20.8 mm long, 8.7 mm wide, and 11.7 mm deep. The drawing shows the Y–Z projection of each convex mesh. The track is horizontal on screen and the gravity arrow shows the incline. Side walls are hidden.</p>
<p>Both use 0.50 shoe friction, 0.30 track friction, and a 0.10 N applied preload. The shoe length, slope, travel, and timing change together. The measured retreats are 2.10 mm and 6.04 mm. Travel of the shoe can exceed that of the softgel.</p>
<p>An ideal interlock checks the lead mesh is inside, both followers are clear, and contact limits are met. The gate then descends over 40 ms. The controller checks again after 20 ms before opening the floor. A complete exit requires the entire lead mesh to pass 5 mm below the floor. A physical sensor, damage threshold, and the complete bottle feed remain untested.</p>
<p>Selected held-out example from MuJoCo 4.2.0, case 1650, seed 777000000, low-grip three-body condition. Solver step 0.25 ms, replay interval 5 ms. Actuator coordinates can lead the displayed pill poses by one solver step. These two traces illustrate the mechanism. They cannot establish a reliability rate or isolate one design change.</p>
</details>
</main>
<script>
'use strict';
const runs=__DATA__;
const $=s=>document.querySelector(s), X=y=>336+7*y, Z=z=>182-7*z;
const box=(a,b,c,d,f)=>`<rect x="${X(a)}" y="${Z(d)}" width="${7*(b-a)}" height="${7*(d-c)}" fill="${f}"/>`;
const line=(x1,y1,x2,y2,color='#54717e',extra='')=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="1.5" ${extra}/>`;
const txt=(x,y,s,size=14,align='middle',fill='#466271',weight=600)=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="${align}" fill="${fill}" font-weight="${weight}">${s}</text>`;

function createPanel(d,which) {
 const key=which?'rev':'ref', el=$('#'+key);
 const desc=which?'At 240 ms the follower cleared the limit by 3.06 mm. The lead softgel fully exited at 413.75 ms.':'At 190 ms the follower still protruded 0.63 mm into the pocket. The interlock withheld release.';
 el.insertAdjacentHTML('beforeend',`<svg class="stage" role="img" aria-label="${which?'Revised':'Reference'} side view. ${desc}" viewBox="0 0 640 330"></svg>
 <div class="info"><div class="row"><span class="status"></span><span class="reading"><i class="swatch"></i><b></b></span></div>
 <div class="track" aria-hidden="true"><span class="marker"></span></div>
 <div class="scale"><span>More clearance</span><span>Limit</span><span>More intrusion</span></div>
 <p class="result">${desc}</p></div>`);
 const g=el.querySelector('svg'), rad=d.angle*Math.PI/180;
 const gx=28+44*Math.sin(rad),gz=23+44*Math.cos(rad);
 g.innerHTML=`<defs>
 <marker id="arrow${key}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 7,3.5 0,7Z" fill="#466271"/></marker>
 <linearGradient id="lead${key}" x2="0" y2="1"><stop stop-color="#26ad98"/><stop offset="1" stop-color="#007367"/></linearGradient>
 <linearGradient id="follow${key}" x2="0" y2="1"><stop stop-color="#f7c684"/><stop offset="1" stop-color="#df8b36"/></linearGradient>
 </defs>
 ${line(28,23,gx,gz,'#466271','marker-end="url(#arrow'+key+')"')}
 ${txt(67,34,'Gravity','14','start')}${txt(67,54,d.angle+'° incline',14,'start','#5c7480',450)}
 ${box(0,d.L,0,d.H,'#e3f2ef')}
 ${box(-3*d.L-22,0,-1,0,'#94a8b1')}
 ${box(0,d.L,d.H,d.H+1,'#94a8b1')}
 ${box(d.L,d.L+1,0,d.H+1,'#94a8b1')}
 ${txt(X(d.L/2),Z(d.H+2.3),'Pocket',15)}
 ${line(X(-44),294,X(-34),294)}${line(X(-44),289,X(-44),299)}${line(X(-34),289,X(-34),299)}
 ${txt(X(-39),317,'10 mm',14)}
 ${line(X(0),Z(-5),X(24),Z(-5),'#a5b9c3','stroke-dasharray="4 4"')}
 ${txt(X(25),Z(-5)+5,'Exit plane',14,'start','#55717e',500)}
 <g class="dynamic"></g>`;
 const slot=g.querySelector('.dynamic');
 return (ms)=>{
   const fr=d.frames[Math.min(Math.round(ms/5),d.frames.length-1)];
   const [t,dy,dz,blade,floor,nose,bodies]=fr;
   const draw=bodies.map(([y,z,poly],i)=>{
     const fill=(i?'follow':'lead')+key;
     const points=poly.map(([a,b])=>X(a)+','+Z(b)).join(' ');
     return `<polygon points="${points}" fill="url(#${fill})" stroke="${i?'#ad601d':'#00695e'}" stroke-width="1.6" stroke-linejoin="round"/>`+
       txt(X(y),Z(z)+6,i+1,18,'middle',i?'#603613':'white',760);
   }).reverse().join('');
   const center=dy-.5*d.l, edge=d.l*d.shoe/2, high=d.h+1.2+dz;
   const gap=-.65-nose, color=gap>=0?'#006b5f':'#a04415';
   const status= t<80?'Settling':t<110?'Shoe presses':t<d.decision-20?'Shoe retracts':t<d.decision?'Checking clearance':
       !which?'Stopped · gate open':t<280?'Gate closing':t<300?'Gate closed':t<390?'Floor opening':t<d.passed?'Falling':'One exited';
   slot.innerHTML=box(floor,d.L+floor,-1,0,'#425c6a')+draw+
     box(center-edge,center+edge,high-.8,high,'#3265b4')+
     line(X(center),Z(high),X(center),Z(high)-17,'#3265b4')+
     txt(X(center),Z(high)-23,'Shoe',14,'middle','#295693')+
     box(-.6,0,d.H+.05+blade,2*d.H+.60+blade,'#775299')+
     line(X(-.65),Z(d.H),X(-.65),Z(-3.3),'#293f4c','stroke-dasharray="3 3"')+
     line(X(-.65),Z(-3.3),X(-6),Z(-6.5))+
     txt(X(-6.5),Z(-6.5)+5,'Limit',14,'end')+
     line(X(nose),Z(-1.6),X(nose),Z(-2.8),color,'style="stroke-width:3px"')+
     line(X(nose),Z(-2.2),X(-.65),Z(-2.2),color,'style="stroke-width:3px"')+
     txt(345,32,'Gate',14,'start','#67418c')+line(340,36,334,Z(2*d.H+.60+blade),'#775299');
   el.querySelector('.clock').textContent=t+' ms'+(ms>t?' · held':'');
   el.querySelector('.status').textContent=status;
   const reading=el.querySelector('.reading'),marker=el.querySelector('.marker');
   reading.style.color=marker.style.color=color;
   reading.querySelector('b').textContent=Math.abs(gap).toFixed(2)+' mm '+(gap>=0?'clear':'short');
   marker.style.left=(50-50*Math.max(-1,Math.min(1,gap/4)))+'%';
 };
}
const render=runs.map(createPanel),slider=$('#seek'),play=$('#play'),timer=$('#timer'),speed=$('#speed');
let playing=false, started=false, clock=240, previous=0, pending;
function paint(time){
 const ms=5*Math.round(time/5);
 slider.value=ms;
 timer.textContent=ms+' / 480 ms';
 render.forEach(f=>f(ms));
 document.querySelectorAll('[data-t]').forEach(b=>b.classList.toggle('on',+b.dataset.t===ms));
}
function pause(){
 playing=false;cancelAnimationFrame(pending);play.textContent=clock>=480?'Replay':'Play';
}
function jump(ms){
 clock=ms;started=true;pause();paint(ms);
}
function step(now){
 if(!playing)return;
 clock=Math.min(480,clock+Math.max(0,now-previous)*Number(speed.value));previous=now;
 paint(clock);
 if(clock>=480)pause();else pending=requestAnimationFrame(step);
}
play.onclick=()=>{
 if(playing){pause();return}
 if(!started||clock>=480)clock=0;
 started=true;playing=true;play.textContent='Pause';previous=performance.now();
 paint(clock);pending=requestAnimationFrame(step);
};
slider.oninput=()=>jump(+slider.value);
document.querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>jump(+b.dataset.t));
document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing)pause()});
paint(clock);
</script>
</html>'''

if __name__ == '__main__':
    main()

