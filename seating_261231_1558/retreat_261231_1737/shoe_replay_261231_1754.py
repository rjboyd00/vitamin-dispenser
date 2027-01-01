"""Rebuild the offline three-softgel comparison in this directory.

Use the project environment with MuJoCo 4.2.0, NumPy, the compiled project
drivers, the extended catalog, and both seven- and ten-depth tables. The page itself
needs only a browser. Replays are checked against four archived rows.
"""
from datetime import datetime
from pathlib import Path
import csv
import gzip
import json
import math

import mujoco as mj
import numpy as np
from checktrain_261231_1750 import Train

BASE = Path(__file__).resolve().parent
CASE, SEED = 579, 1905579000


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


def replay(near, row):
    """Recover the actual lot dimensions, shoe bounds, and recorded dynamics."""
    option = '0_1_base' if near else '0_0_base'
    delta = np.random.default_rng(SEED+100000000).uniform(-.10, .10, 6)
    for key, val in zip(('errL','errW','errH','lotL','lotW','lotH'), delta):
        assert format(val, '.9g') == row[key]
    a = Train(CASE, (0, int(near), 'base'), delta, dt=float(row['dt']),
              grip=float(row['grip']), track=float(row['track']))
    result, trace = a.run(SEED, 8, draw=.110, record=True)
    assert row['profile'] == option and int(row['row']) == a.id
    for key, val in result.items():
        if key != 'frames':
            assert format(val, '.7g') == row[key], (key, val, row[key])
    assert not result['code'] and bool(result['clean']) == near
    assert bool(result['clear']) == near and result['seated']
    assert np.allclose([a.L, a.W, a.H, a.l, a.w, a.h],
                       [15.62579, 9.62838, 11.70379, 14.87482, 8.87222, 8.90550])
    assert np.array_equal(np.round(1000*trace[:, 0]).astype(int), np.arange(len(trace))*5)
    frames = [project(a, r) for r in trace]
    assert abs(frames[48][5]-result['nose_mm']) < .00001
    shoe = a.model.geom('shoe')
    pad_y, pad_z = shoe.pos[1:]
    half, height = shoe.size[1:]
    assert math.isclose(pad_y+half, -.70 if near else -3.404, abs_tol=1e-6)
    print(option, a.dt, 'verified archive row, nose', format(result['nose_mm'], '.7g'))
    return dict(angle=23, stroke=8, draw=110, decision=240, center=pad_y, edge=half,
                high=pad_z+height, thickness=2*height, L=a.L, H=a.H, frames=frames,
                retreat=result['retreat_mm'], passed=1000*result['passage_s'])


def main():
    with gzip.open(BASE/'train_261231_1750.csv.gz', 'rt') as f:
        matches = [r for r in csv.DictReader(f) if int(r['case']) == CASE and
                   int(r['seed']) == SEED and float(r['grip'])==.5 and float(r['track'])==.30]
    assert len(matches)==4
    for dt in (.000125, .00025):
        selection = {r['profile']:r for r in matches if float(r['dt'])==dt}
        arms = [replay(False, selection['0_0_base']), replay(True, selection['0_1_base'])]
        assert arms[0]['frames'][0] == arms[1]['frames'][0]
        assert [len(a['frames']) for a in arms] == [49, 97]
    # Show only the 0.25 ms pair. The finer pair is a numerical check.
    html = PAGE.replace('__DATA__', json.dumps(arms, separators=(',', ':'), allow_nan=False))
    path = BASE / datetime.now().strftime('shoe_position_%y%m%d_%H%M.html')
    with path.open('x', encoding='utf-8') as f:
        f.write(html)
    print(path.name, 'verified both step sizes and', sum(len(a['frames']) for a in arms), 'displayed frames')


PAGE = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Where should the grip shoe start?</title>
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
<header><span>Ten-depth cassette &nbsp; / &nbsp; Case 579</span><span>3D simulation · Side view</span></header>
<h1>What changed when the shoe moved 2.70 mm closer?</h1>
<p class="lede">Both shoes pull back 8 mm. Only the starting position changes. The centered shoe pulled the follower back, then it slid forward again. Starting closer to the gate kept the follower back by 4.98 mm at the check and let one softgel through.</p>
<div class="tools">
<button id="play" title="Play from the start or pause the replay">Play</button>
<input id="seek" class="scrub" type="range" min="0" max="480" step="5" value="240" aria-label="Replay time in milliseconds">
<output id="timer"></output>
<select id="speed" aria-label="Playback speed">
<option value=".05">20× slower</option><option value=".1">10× slower</option><option value=".25">4× slower</option><option value="1">Real time</option>
</select>
</div>
<nav class="keys" aria-label="Jump to event">
<button data-t="0">Start</button><button data-t="110">Pull begins</button><button data-t="175">Paths diverge</button>
<button data-t="210">Follower returns</button><button data-t="240">Clearance check</button><button data-t="300">Floor opens</button><button data-t="420">Exit</button>
</nav>
<div class="cards">
<article id="ref">
<div class="title"><div class="row"><h2>Centered shoe</h2><span class="clock"></span></div>
<div class="spec">Front edge starts 3.40 mm behind the entrance</div></div>
</article>
<article id="rev">
<div class="title"><div class="row"><h2>Near the gate</h2><span class="clock"></span></div>
<div class="spec">Front edge starts 0.70 mm behind the entrance</div></div>
</article>
</div>
<div class="legend">
<span><i style="--c:var(--lead)"></i>1 · Lead softgel</span>
<span><i style="--c:#d98c3c"></i>2, 3 · Followers</span>
<span><i style="--c:var(--shoe)"></i>Grip shoe</span>
<span><i style="--c:var(--blade)"></i>Gate</span>
<span><i style="--c:var(--floor)"></i>Sliding floor</span>
</div>
<p class="caption">Both followers must stay at least <b>0.65 mm</b> behind the entrance during the 20 ms before the gate closes. The dashed lines mark that limit. The small plots follow the leading edge of the queue up to the clearance check. The timeline freezes each run at its last recorded pose.</p>
<details><summary>Dimensions, controls, and limits of this comparison</summary>
<p>Both simulations start with three identical rigid 14.87 × 8.87 × 8.91 mm softgel models in the same poses. The pocket is 15.63 mm long, 9.63 mm wide, and 11.70 mm deep after simulated tolerance variation. The drawing shows the Y–Z projection of each convex mesh. The track is horizontal on screen and the gravity arrow shows the incline. Side walls are hidden.</p>
<p>Both use 0.50 shoe friction, 0.30 track friction, and a 0.10 N applied preload. Both use a 7.99 mm shoe, a 23° slope, and an 8 mm stroke over 110 ms. The front edge starts 2.704 mm closer to the entrance in the second run. The centered shoe left the follower 0.008 mm farther forward at the clearance check.</p>
<p>An ideal interlock checks the lead mesh is inside, both followers are clear, and contact limits are met. The gate then descends over 40 ms. The controller checks again after 20 ms before opening the floor. A complete exit requires the entire lead mesh to pass 5 mm below the floor. A physical sensor, damage threshold, and the complete bottle feed remain untested.</p>
<p>Selected example from MuJoCo 4.2.0, case 579, seed 1905579000, low-grip three-body condition. Solver step 0.25 ms, replay interval 5 ms. Actuator coordinates can lead the displayed pill poses by one solver step. Both outcomes repeated at a 0.125 ms solver step with the same starting poses. This selected pair cannot establish a reliability rate.</p>
</details>
</main>
<script>
'use strict';
const runs=__DATA__;
const $=s=>document.querySelector(s), X=y=>324+7*y, Z=z=>182-7*z;
const box=(a,b,c,d,f)=>`<rect x="${X(a)}" y="${Z(d)}" width="${7*(b-a)}" height="${7*(d-c)}" fill="${f}"/>`;
const line=(x1,y1,x2,y2,color='#54717e',extra='')=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="1.5" ${extra}/>`;
const txt=(x,y,s,size=14,align='middle',fill='#466271',weight=600)=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="${align}" fill="${fill}" font-weight="${weight}">${s}</text>`;

function createPanel(d,which) {
 const key=which?'rev':'ref', el=$('#'+key);
 const desc=which?'At 240 ms the follower cleared the limit by 2.59 mm. The lead softgel fully exited at 415.75 ms.':'At 240 ms the follower still protruded 1.74 mm into the pocket. The interlock withheld release.';
 el.insertAdjacentHTML('beforeend',`<svg class="stage" role="img" aria-label="${which?'Near gate':'Centered'} side view. ${desc}" viewBox="0 0 640 330"></svg>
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
 const points = d.frames.filter(fr=>fr[0]<=240).map(fr=>(92+fr[0]*1.81)+','+(36+fr[5]*9)).join(' ');
 const history=document.createElementNS('http://www.w3.org/2000/svg','svg');
 history.setAttribute('viewBox','0 0 540 78');
 history.setAttribute('role','img');
 history.setAttribute('aria-label','Follower clearance profile from zero to 240 milliseconds. Above the dashed line is clear.');
 history.style.cssText='display:block;width:100%;margin-top:6px';
 history.innerHTML=
  '<rect x="92" y="1" width="434.4" height="29.15" fill="#eef8f5"/>'+
  '<rect x="92" y="30.15" width="434.4" height="29.85" fill="#fcf3ea"/>'+
  line(92,30.15,526.4,30.15,'#6b7d85','stroke-dasharray="4 4"')+
  txt(80,18,'Clear',14,'end','#195b53')+txt(80,53,'Short',14,'end','#984716')+
  txt(92,75,'0 ms',13,'start')+txt(309,75,'120 ms',13)+txt(526,75,'240 ms',13,'end')+
  '<polyline fill="none" stroke="#213f58" stroke-width="2.4" points="'+points+'"/>'+
  '<circle r="4.5" stroke="white" stroke-width="1.5" fill="#213f58"/>';
 el.querySelector('.result').before(history);
 const cursor=history.querySelector('circle');
 const slot=g.querySelector('.dynamic');
 return (ms)=>{
   const fr=d.frames[Math.min(Math.round(ms/5),d.frames.length-1)];
   const [t,dy,dz,blade,floor,nose,bodies]=fr;
   const ix=Math.min(t,240);
   cursor.setAttribute('cx',92+ix*1.81);
   cursor.setAttribute('cy',36+9*d.frames[ix/5][5]);
   const draw=bodies.map(([y,z,poly],i)=>{
     const fill=(i?'follow':'lead')+key;
     const points=poly.map(([a,b])=>X(a)+','+Z(b)).join(' ');
     return `<polygon points="${points}" fill="url(#${fill})" stroke="${i?'#ad601d':'#00695e'}" stroke-width="1.6" stroke-linejoin="round"/>`+
       txt(X(y),Z(z)+6,i+1,18,'middle',i?'#603613':'white',760);
   }).reverse().join('');
   const center=dy+d.center, edge=d.edge, high=d.high+dz;
   const gap=-.65-nose, color=gap>=0?'#006b5f':'#a04415';
   const status= t<80?'Settling':t<110?'Shoe presses':t<d.decision-20?'Shoe retracts':t<d.decision?'Checking clearance':
       !which?'Stopped · gate open':t<280?'Gate closing':t<300?'Gate closed':t<390?'Floor opening':t<d.passed?'Falling':'One exited';
   slot.innerHTML=box(floor,d.L+floor,-1,0,'#425c6a')+draw+
     box(center-edge,center+edge,high-d.thickness,high,'#3265b4')+
     line(X(center),Z(high),X(center),Z(high)-17,'#3265b4')+
     txt(X(center),Z(high)-23,'Shoe',14,'middle','#295693')+
     box(-.6,0,d.H+.05+blade,2*d.H+.60+blade,'#775299')+
     line(X(-.65),Z(d.H),X(-.65),Z(-3.3),'#293f4c','stroke-dasharray="3 3"')+
     line(X(-.65),Z(-3.3),X(-6),Z(-6.5))+
     txt(X(-6.5),Z(-6.5)+5,'Limit',14,'end')+
     line(X(nose),Z(-1.6),X(nose),Z(-2.8),color,'style="stroke-width:3px"')+
     line(X(nose),Z(-2.2),X(-.65),Z(-2.2),color,'style="stroke-width:3px"')+
     txt(333,32,'Gate',14,'start','#67418c')+line(328,36,322,Z(2*d.H+.60+blade),'#775299');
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

