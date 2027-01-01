"""Build a local HTML playlist. The videos are loaded from neighboring files on demand."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAPTERS = {
    "Drive profiles": "Compare how the staircase picks up speed. Watch the tablet at the leading edge as torque, mass, stiffness, or cadence changes.",
    "Last tooth": "The last tooth hands the tablet to a fixed landing. Watch whether its leading edge clears the seam before the tooth retracts.",
    "Landing lip": "A small drop or bevel changes the step onto the landing. Watch for a tablet that tips forward or hooks its trailing corner.",
    "Center gap": "The center spine supports the tablet between the blades. Look for one corner slipping down as the spine changes width or height.",
    "Roller axes": "Follow the first tablet into the guide. Changing roller angle, position, or spin can turn a tablet or drive it sideways against a wall.",
    "Transfer geometry": "Follow the gap between the moving stairs and the stationary guide. The designs vary the bridge, overhead clearance, side walls, and roller contact.",
    "Guide entrance": "The side walls narrow at different points. Watch which side touches first and whether the other edge has room to swing.",
    "Carriage mass": "The guide sits on a moving carriage. Compare the tablet’s motion as the modeled mass and balance change.",
    "Braking": "Watch the tablet behind the leader when the pocket triggers. These runs change when and how the drive stops or backs off.",
    "Bridge fingers": "Small fingers reach into the gap at the top of the stairs. Watch whether they support the leading corner while the next tooth moves away.",
    "Finger and tooth pairs": "The bridge changes at the top, while a ramp replaces selected teeth at the feed end. Watch both the first pickup and the last transfer.",
    "Roller direction": "Compare a roller angled along or across the guide, with or without flared walls. Watch whether an upright tablet lies down before the pocket.",
    "Pocket and floor": "Watch the leading edge enter the pocket and the trailing edge clear the moving floor. The runs change edges, wall shape, or modeled friction.",
    "Surface friction": "These trials set the sliding friction coefficient to 0.14 on either the guide walls or the track. The surfaces look identical in the cutaway.",
    "Diagonal guides": "An angled guide can turn a corner before the pocket narrows. Watch for a tablet caught between opposing contacts.",
    "Long roller": "The roller reaches farther upstream into the wider guide. Watch how soon it touches the tablet, and whether the tablet lies flat before entering the pocket.",
    "Passive guides": "These versions remove roller contact. Compare the open channel with a fixed plate on either side or across the full width.",
    "Blocked approach": "The same centered long roller runs with a different initial pile. The leading tablet stalls in the guide before the pocket triggers.",
    "Edge starts": "One triangular tablet starts on edge with a 6° lean at the guide entrance. This isolates the guide from the rest of the feed.",
    "Shape panel": "Each clip tests the same roller design with five copies of a single model. Watch for changes in orientation as both size and shape vary."
}
NOTES = {
    "Drive profiles": {
        "stock": "Immediate start.",
        "ramped": "An 80 ms start ramp.",
        "balanced": "Reference drive at 18 Hz.",
        "slow": "Cadence reduced from 18 to 14 Hz."
    },
    "Last tooth": {
        "lower": "A 1.65 mm drop.",
        "wide": "A 3 mm flare.",
        "tip": "The left tip rises 1.8 mm and the right tip rises 0.48 mm.",
        "heel": "Both heel edges rise 2.7 mm.",
        "short": "Stroke scaled to 78%.",
        "combo": "The drop, flare, and heel fill are combined."
    },
    "Landing lip": {
        "step05": "A 0.5 mm drop.",
        "step1": "A 1 mm drop.",
        "bevel7": "A beveled edge.",
        "step05heel": "A 0.5 mm drop paired with a 2.7 mm heel lift.",
        "bevel7heel": "The bevel is paired with a 2.7 mm heel lift."
    },
    "Center gap": {
        "gap18": "The spine narrows by 0.5 mm per side, with a 0.5 mm drop.",
        "raise": "The spine rises 2 mm, with a 0.5 mm drop.",
        "both18": "Narrower spine, 2 mm lift, and 0.5 mm drop.",
        "gap18base": "The spine narrows by 0.5 mm per side, with the original landing."
    },
    "Roller axes": {
        "oblique": "The roller axis turns 45° on the right.",
        "oblique_r": "The roller axis turns −45° on the left.",
        "twist": "The roller axis turns 90°.",
        "uphill": "The right roller runs in reverse."
    },
    "Carriage mass": {
        "carrier": "A 3 g carriage.",
        "balanced3": "A 3 g carriage with the balance correction enabled."
    },
    "Braking": {
        "late_stop": "Stop delay of 115 ms.",
        "stop": "Stop delay of 2 ms."
    },
    "Bridge fingers": {
        "deck": "One fixed finger per side, with the moving shelf raised 5 mm.",
        "twin": "Two 1.45 mm fingers per side with 0.40 mm lateral clearance.",
        "triple": "Three 0.9 mm fingers per side with 0.375 mm lateral clearance.",
        "trideck": "Three fingers per side, with the moving shelf raised 5 mm.",
        "one": "The first pickup tooth becomes a ramp.",
        "two": "A ramp spans two pickup teeth.",
        "three": "A ramp spans three pickup teeth.",
        "half": "The three-tooth ramp uses half the relief."
    },
    "Finger and tooth pairs": {
        "tri0": "Triple bridge with the original pickup teeth.",
        "tri1": "Triple bridge with one tooth replaced by a ramp.",
        "tri2": "Triple bridge with two teeth replaced by a ramp.",
        "single2": "Single bridge with two teeth replaced by a ramp."
    },
    "Roller direction": {
        "tri2": "Two-tooth reference design.",
        "flare": "Guide walls widen toward the top.",
        "bias": "The roller axis turns 48°.",
        "cross": "The roller axis turns 90°.",
        "biasfan": "A 48° roller and flared walls.",
        "wide": "A repositioned 90° roller with flared walls."
    },
    "Pocket and floor": {
        "peel": "The floor edge has a 0.55 mm bevel over 1.4 mm.",
        "fall": "The floor falls 0.35 mm from one end to the other.",
        "straight": "Straight pocket walls retain the entrance width.",
        "nose": "The underside of the shoe has a 0.37 mm bevel.",
        "liner": "Wall and track sliding friction coefficient of 0.14.",
        "limit": "Wall and track sliding friction coefficient of 0.05."
    },
    "Diagonal guides": {
        "scoop": "This version also changes the taper and sets the friction coefficient to 0.14."
    },
    "Long roller": {
        "long": "Centered roller with a length limit of 22 mm. Compare film 124 for the same geometry with a different starting pile.",
        "offset": "The roller shifts to one side.",
        "continuous": "The offset roller runs continuously.",
        "reverse": "The offset roller uses the reverse drive program."
    },
    "Passive guides": {
        "bare": "The channel has no roller or top plate in contact.",
        "left": "A fixed plate extends from the left.",
        "right": "A fixed plate extends from the right.",
        "roof": "A fixed plate spans the guide."
    },
    "Blocked approach": {
        "long": "Compare film 116. The model, time step, and roller are the same. The seed changes from 602 to 601."
    },
    "Shape panel": {
        "capsule": "The simulator confirms a release, but the first command fails an additional check.",
        "triangle": "This repeats the setup of film 116 and is not an independent trial."
    },
    "Edge starts": {
        "bare": "The channel has no roller or top plate in contact.",
        "left": "A fixed plate extends from the left.",
        "right": "A fixed plate extends from the right.",
        "roof": "A fixed plate spans the guide.",
        "long": "Centered long roller, with a single tablet already at the guide.",
        "offset": "The roller shifts to one side.",
        "continuous": "The offset roller runs continuously.",
        "reverse": "The offset roller uses the reverse drive program.",
        "tri2": "Original shorter roller, with a single tablet already at the guide."
    }
}
PAGE = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light">
<title>Open Dispenser · Mechanism films</title>
<style>
:root{font:15px/1.46 system-ui,-apple-system,sans-serif;color:#153347;background:#edf1f3;--muted:#4d687b;--teal:#116961;--line:#d6e0e6}
*{box-sizing:border-box}body,h1,h2,h3,p,dl,dd{margin:0}main{max-width:1520px;margin:auto;padding:0 clamp(12px,3.5vw,58px) 30px}
a{color:#145e77}a:hover{text-decoration:underline}button,a,select,input{font:inherit}button,select,input,.action{padding:9px 12px;color:#163b4e;background:white;border:1px solid #bfd0d9;border-radius:8px;font-size:13px;min-height:39px}button,select,.action{cursor:pointer;font-weight:620}.action{text-decoration:none;display:inline-flex;align-items:center;justify-content:center;gap:6px}button:disabled{cursor:default;opacity:.48}
button:hover:not(:disabled),.action:hover{border-color:#648391;background:#f3f8fa}
:focus-visible{outline:3px solid #b56700;outline-offset:2px}
#nav{display:flex;align-items:center;flex-wrap:wrap;gap:9px;padding:17px 0 14px;border-bottom:1px solid #cdd9df}
.brand{display:flex;align-items:center;gap:11px;font-weight:750;letter-spacing:.16em;font-size:11px;margin-right:auto}
.brand svg{width:35px;height:35px;border-radius:9px;background:#123347}.brand span{border-left:1px solid #b5c2ca;padding-left:13px;color:#4b687c;font-weight:560}
header{display:flex;justify-content:space-between;gap:14px;align-items:end;flex-wrap:wrap;margin:24px 0 18px}
h1{font:500 clamp(30px,3.25vw,49px)/1.1 Georgia,serif;letter-spacing:-.035em}header p{margin-top:7px;color:var(--muted)}
h2{font-size:clamp(18px,1.65vw,25px);letter-spacing:-.02em;line-height:1.2}
#totals{display:flex;align-items:center;gap:18px;font-size:13px;color:var(--muted)}#totals b{display:block;font-size:22px;color:#173b50;font-variant-numeric:tabular-nums}
small,dt,.label,label{font-weight:730;letter-spacing:.09em;font-size:10px;color:var(--muted);text-transform:uppercase}
.layout{display:grid;grid-template-columns:minmax(0,1fr) clamp(300px,28vw,400px);gap:18px;align-items:start}
.card{min-width:0;background:white;border:1px solid #d6e2e7;box-shadow:0 8px 24px #13304908;border-radius:16px;overflow:hidden}
.name,.transport,.filters,.copy,.meta,.context{padding:15px clamp(14px,1.6vw,25px)}
.name,.transport,.counter,.copy{display:flex;align-items:center;gap:9px;justify-content:space-between;flex-wrap:wrap}
.name .label{display:block;color:var(--teal);margin-bottom:5px}
#result{padding:5px 9px;border-radius:6px;font-size:12px;font-weight:650;color:#744018;background:#fff1dc}
#result.ok{color:#146354;background:#e1f2ea}#movie{display:block;width:100%;max-height:56vh;min-height:190px;aspect-ratio:16/9;object-fit:contain;background:#122c40}
.transport{border-bottom:1px solid var(--line);padding-top:12px;padding-bottom:12px;justify-content:flex-start}
#auto,#nav .primary{background:#143d54;border-color:#143d54;color:white}
#auto{margin-left:auto}#auto[aria-pressed=true]{background:#0b736b}
#auto:hover,#nav .primary:hover{background:#0d5f61}
#position,#number{font:12px ui-monospace,monospace;color:var(--muted)}
#prompt{color:var(--muted);font-size:13px;margin:0 20px;padding-top:10px}
.context{padding-bottom:12px}.context p{margin-top:5px;max-width:78ch}#note{color:#234354}#detail{font-size:13px;color:var(--muted)}
.meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(86px,1fr));gap:13px;background:#f6f9fa;border-block:1px solid #e2eaee}
dd{color:#1e4154;font-size:14px;font-weight:600;font-variant-numeric:tabular-nums;margin-top:3px;overflow-wrap:anywhere}
.copy{gap:10px;padding-top:12px;padding-bottom:13px}
#evidence{flex:1 1 260px;font-size:12px;color:var(--muted)}
#evidence b{color:#1b5263}#more{font-size:13px;line-height:1.55;color:var(--muted);margin:14px 5px 0}
#status{font-size:13px;color:#813c1b;background:#fff4ee;padding:14px}
#sharetext{flex:1 1 100%;min-width:0}
#browser{display:flex;flex-direction:column;max-height:clamp(575px,84vh,915px)}
.filters{display:grid;gap:9px;padding:15px 15px 12px;border-bottom:1px solid var(--line);background:#f8fafb}
.filters select,.filters input{display:block;margin-top:4px;min-width:0;max-width:100%;width:100%;font-weight:500;font-size:14px}
.counter{gap:4px}#reset{font-size:12px;padding:2px 5px;background:none;border:0;min-height:29px;text-decoration:underline;color:#125968}
#clips{overflow:auto;scrollbar-gutter:stable;list-style:none;padding:0 7px 16px;margin:0;overscroll-behavior:contain}
#clips li{margin:1px 0}#clips .category{font-size:12px;font-weight:710;color:#416478;padding:13px 10px 6px;position:sticky;top:0;background:#fff;z-index:1}
.item{width:100%;display:flex;align-items:center;text-align:left;gap:10px;border:1px solid transparent;border-radius:8px;padding:10px 8px;font-weight:540;overflow-wrap:anywhere}
.item[aria-current=true]{background:#e3f4ef;border-color:#8dc6ba;color:#0a5d56}
.ordinal{font:12px ui-monospace,monospace;color:#526f80}.indicator{margin-left:auto;color:var(--teal);font-weight:740}
#empty{padding:20px;font-size:14px}details{padding-top:15px}summary{font-weight:650;cursor:pointer;color:#185163}
footer{font-size:12px;color:var(--muted);line-height:1.65;max-width:100ch;padding-inline:4px}
footer p{margin-top:6px}kbd,code{font:12px/1.5 ui-monospace,monospace}
@media(max-width:975px){.layout{grid-template-columns:1fr}#browser{max-height:620px}.filters{grid-template-columns:1fr 1fr}.counter{grid-column:1/-1}#movie{max-height:60vh}.brand{flex-basis:100%;margin-bottom:6px}#nav{gap:6px}.action{font-size:12px;padding:7px 10px}}
@media(max-width:570px){#totals{gap:14px;font-size:12px}#totals b{font-size:18px}.filters{grid-template-columns:1fr}.transport{gap:8px}#auto{margin-left:0;flex-grow:1}.meta{grid-template-columns:repeat(3,1fr)}.filters input,.filters select{font-size:16px}#movie{min-height:0}header{margin-top:16px}#frameLabel{display:none}}
.samples{display:flex;align-items:center;gap:10px 17px;flex-wrap:wrap;font-size:13px;font-weight:600;margin:16px 0 4px;padding:15px 0;border-block:1px solid var(--line)}.layout>div{min-width:0}.filters>*{min-width:0}#clips{min-height:0}</style></head><body><main>
<nav id="nav" aria-label="More ways to explore">
<div class="brand"><svg viewBox="0 0 34 34" aria-hidden="true"><path d="M6 23h6v-6h6v-6h8" stroke="#6fd4c7" stroke-width="3" fill="none"/><path d="M15 25h5v-6h7" stroke="#ffad4c" stroke-width="3" fill="none"/><circle cx="10" cy="10" r="3.2" fill="#fff"/></svg>OPEN DISPENSER <span>FILM LIBRARY</span></div>
<a class="action primary" href="tour_270101_1145.mp4">▶ Overview</a><a class="action" href="viewer_270101_1141.html">Interactive 3D</a><a class="action" href="earlier_270101_1143.html">Earlier studies</a>
<a class="action" href="releases_270101_1142/pockets_270101_1145.html">Pocket studies</a><a class="action" href="supplements_270101_1150.html">More films</a>
</nav>
<header><div><h1>Inside the dispenser</h1><p>Watch the stairs feed the guide, then follow the first request for a single tablet.</p></div>
<div id="totals"><span><b id="countAll"></b>Clips</span><span><b id="countChapters"></b>Chapters</span><span><b id="countChecked"></b>Archive matches</span></div></header>
<div class="layout">
<div><section class="card" aria-label="Selected recording">
<div class="name"><div aria-live="polite"><span class="label" id="chapterTitle"></span><h2 id="title"></h2></div><span id="result"></span></div>
<video id="movie" playsinline controls muted preload="metadata" aria-describedby="note detail" aria-label="Recorded rigid-body simulation"></video>
<div id="status" role="alert" hidden></div>
<div class="transport">
<button id="prev" title="Previous match">← Previous</button><span id="position"></span><button id="next" title="Next match">Next →</button>
<button id="auto" aria-pressed="false">▶ Play through chapter</button>
</div><p id="prompt" role="status" hidden></p>
<div class="context"><div class="label">What to watch</div><p id="note"></p><p id="detail"></p></div>
<dl class="meta"><div><dt>Model</dt><dd id="model"></dd></div><div><dt>Starting pills</dt><dd id="count"></dd></div><div><dt>Seed</dt><dd id="seed"></dd></div><div><dt>Time step</dt><dd id="step"></dd></div><div><dt>Pocket trigger</dt><dd id="trigger"></dd></div></dl>
<div class="copy"><p id="evidence"></p><a id="file" class="action" href="">Open MP4</a><button id="share">Copy clip link</button><input id="sharetext" aria-label="Local link for current clip" readonly hidden></div>
</section>
<p id="more">Each film is a simulation rerun. A confirmed release can still fail an additional check. The film and result describe the first command only. These clips are examples, so use the repeated trials to compare reliability.</p></div>
<aside id="browser" class="card" aria-label="Find a recording">
<div class="filters"><div><label for="category">Chapter</label><select id="category"><option value="">All chapters</option></select></div>
<div><label for="search">Search clips</label><input id="search" type="search" placeholder="Roller, model, seed, or result" autocomplete="off"></div>
<div class="counter"><span id="number" role="status"></span><button id="reset">Clear filters</button></div></div>
<p id="empty" hidden>No clips match. Try a shorter term or clear the filters. The previous clip stays visible.</p>
<ul id="clips" aria-label="Matching recordings"></ul></aside></div>
<nav aria-label="Selected examples" class="samples">Compare <a href="#clip=116">Centered roller</a> <a href="#clip=124">Guide stall</a> <a href="#clip=126">Edge start</a> <a href="#clip=135">Capsule</a> <a href="#clip=141">Diamond</a> <a href="#clip=150">Teardrop</a></nav><footer><details><summary>How to read these films</summary>
<p>The chapter control plays matching clips from the current selection through the last match in that chapter. Previous and Next move through all matches. Links select a clip directly and work on this computer while the files remain in place.</p>
<p>Films play at 0.30× speed. The pink mark on the line indicates a simulated trigger. The time step is the simulated time between physics updates. The pocket trigger marks the virtual detection event, measured from the start of the command. The clock printed in the film shows simulated time.</p>
<p>An archive match indicates a comparison with recorded simulation metrics. The video itself was regenerated. The simulated geometry, motion, and sensors still need physical testing.</p>
<p id="provenance"></p>
</details></footer>
</main>
<script>
const records=__RECORDS__,chapters=__CHAPTERS__,notes=__NOTES__;

'use strict';
const $ = id => document.getElementById(id);
const put = (id, text) => { $(id).textContent=text; };
const movie=$('movie'), category=$('category'), search=$('search'), clips=$('clips');
const chapterNames=[...new Set(records.map(r=>r.chapter))];
const results={strict:'One confirmed release',guide:'Guide stall',entrance:'Stopped at entrance',optical:'Optical veto',numerical:'Solver flag',seat:'Seating check failed',warning:'Warning flagged'};
const code=r=>String(r.num).padStart(3,'0');
const label=r=>r.key.replaceAll('_',' ').replace(/^[a-z]/,s=>s.toUpperCase());
const desc=r=>notes[r.chapter]?.[r.key] || '';
const node=(tag,txt,cls)=>{
  const el=document.createElement(tag); el.textContent=txt; el.className=cls; return el;
};
const byHash=()=>records.find(r=>r.num===Number(new URLSearchParams(location.hash.slice(1)).get('clip')));
let current, matches=[], buttons=new Map(), queue=false;
function announce(msg=''){put('prompt',msg);$('prompt').hidden=!msg;}
function auto(enabled){
  queue=enabled;
  $('auto').setAttribute('aria-pressed',String(enabled));
  put('auto',enabled?'Stop chapter playback':'▶ Play through chapter');
}
function play(){
  const target=current;
  movie.play().catch(error=>{
    if(target!==current||error.name==='AbortError') return;
    auto(false);announce('Press Play on the video to start this clip.');
  });
}
function update(){
  const i=matches.indexOf(current);
  put('position',i<0?'No matches':(i+1)+' / '+matches.length);
  $('prev').disabled=i<=0;
  $('next').disabled=i<0||i===matches.length-1;
  $('auto').disabled=i<0;
  for(const [r,el] of buttons){
    if(r!==current) {el.removeAttribute('aria-current');continue;}
    el.setAttribute('aria-current','true');
    const rect=el.getBoundingClientRect(), frame=clips.getBoundingClientRect();
    if(rect.top<frame.top+36 || rect.bottom>frame.bottom-4)
      clips.scrollTop+=rect.top-frame.top-(frame.height-rect.height)*.45;
  }
}
function select(r,go=false){
  if(!r)return;
  announce();$('sharetext').hidden=true;
  const changed=current!==r;
  if(changed){
    current=r;movie.pause();
    $('status').hidden=true;
    movie.src=r.path;
    const hash='#clip='+r.num;
    if(location.hash!==hash){
      try{history.replaceState(null,'',hash);}catch(_){location.hash=hash;}
    }
    put('chapterTitle',r.chapter+'  /  Film '+code(r));
    put('title',label(r));
    document.title=label(r)+' · '+r.chapter+' · Open Dispenser';
    put('result',r.outcome==='strict'&&!r.screen?'One confirmed · check failed':results[r.outcome]||r.outcome);
    $('result').className=r.screen?'ok':'';
    put('note',chapters[r.chapter]);
    put('detail',desc(r));
    $('detail').hidden=!desc(r);
    put('model',r.case);put('seed',r.seed);put('count',r.count);
    put('step',r.us+' µs');put('trigger',r.trigger<0?'None':(r.trigger/1000).toFixed(3)+' s');
    $('file').href=r.path;
    const source=r.checked?'Rerun matched archived metrics.':'Rerun without an archive comparison.';
    $('evidence').replaceChildren(node('b',source,''),document.createTextNode(
      ' The first command '+(r.screen?'passed':'failed')+' the simulation checks. The run included '+r.nsteps+' command'+(r.nsteps===1?'':'s')+'.'));
    put('provenance','First command · '+r.outcome+' · '+r.through+' through · '+r.confirmed+' confirmed. Starting pose ID '+r.pose+'.');
  }
  update();
  if(go){if(!changed&&movie.ended)movie.currentTime=0; play();}
}
function choose(r){
  const playing=!movie.paused;
  auto(false);select(r,playing);
}
function browse(preferred=current){
  auto(false);announce();
  const terms=search.value.toLowerCase().trim().split(/\s+/);
  matches=records.filter(r=>{
    if(category.value&&r.chapter!==category.value)return false;
    const haystack=[code(r),r.key,label(r),r.chapter,r.case,r.seed,r.pose,r.outcome,results[r.outcome],desc(r),
      r.checked?'archive match':'unchecked',r.screen?'screen passed':'screen failed'].join(' ').toLowerCase();
    return terms.every(t=>haystack.includes(t));
  });
  $('empty').hidden=matches.length!==0;
  put('number',matches.length+' of '+records.length+' clips');
  clips.replaceChildren(); buttons.clear();let last;
  for(const r of matches){
    if(last!==r.chapter){
      last=r.chapter;const h=node('li',last,'category');clips.append(h);
    }
    const li=node('li','',''), b=node('button','','item');
    b.append(node('span',code(r),'ordinal'),node('span',label(r),''),
      node('span',r.screen?'1 ✓':r.outcome==='strict'?'check':r.outcome,'indicator'));
    b.setAttribute('aria-label','Film '+r.num+', '+r.chapter+', '+label(r)+', '+results[r.outcome]);
    b.onclick=()=>choose(r);buttons.set(r,b);li.append(b);clips.append(li);
  }
  if(matches.length) select(matches.includes(preferred)?preferred:matches[0]);else update();
}
function reset(r){search.value='';category.value='';browse(r);}
for(const chapter of chapterNames)category.add(new Option(chapter,chapter));
put('countAll',records.length);put('countChapters',chapterNames.length);
put('countChecked',records.filter(r=>r.checked).length);
$('reset').onclick=()=>reset(current);
category.onchange=search.oninput=()=>browse();
$('next').onclick=()=>choose(matches[matches.indexOf(current)+1]);
$('prev').onclick=()=>choose(matches[matches.indexOf(current)-1]);
$('auto').onclick=()=>{
  announce();
  if(queue){auto(false);movie.pause();return;}
  auto(true);select(current,true);
};
movie.onended=()=>{
  if(!queue)return;
  const next=matches[matches.indexOf(current)+1];
  if(next?.chapter===current.chapter)select(next,true);
  else {auto(false);announce('End of the matching clips in '+current.chapter+'.');}
};
movie.onerror=()=>{
  auto(false);$('status').hidden=false;
  put('status','Could not load this recording. Keep the clips folder beside this page and try Open MP4.');
};
$('share').onclick=async()=>{
  const url=location.href.split('#')[0]+'#clip='+current.num;
  try{await navigator.clipboard.writeText(url);announce('Copied this local clip link.');}
  catch(_){
    const field=$('sharetext');field.hidden=false;field.value=url;field.select();
    announce('Copy the selected local link.');
  }
};
window.addEventListener('hashchange',()=>{const r=byHash();if(r&&(r!==current||!matches.includes(r)))reset(r);});
browse(byHash()||records.find(r=>r.chapter==='Long roller'&&r.key==='long')||records[0]);
</script></body></html>'''


def embedded(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', r'\u003c')


def build(rows):
    keys = set('num chapter key path trigger checked seed case count us outcome pose screen through confirmed nsteps'.split())
    if not rows or any(not keys.issubset(r) for r in rows):
        raise ValueError('Playlist has missing fields or no entries.')
    if [r['num'] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError('Playlist numbering changed.')
    if any(r['chapter'] not in CHAPTERS for r in rows):
        raise ValueError('Unknown chapter. Please add its description.')
    for row in rows:
        path = Path(row['path'])
        if path.is_absolute() or '..' in path.parts or path.suffix != '.mp4':
            raise ValueError(f'Expected a relative MP4 path, got {path}')
    return (PAGE.replace('__RECORDS__', embedded(rows))
            .replace('__CHAPTERS__', embedded(CHAPTERS))
            .replace('__NOTES__', embedded(NOTES)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=HERE / 'mechanism_gallery_270101_1145.html')
    parser.add_argument('--verify', action='store_true', help='Verify the existing page and linked files without rewriting.')
    args = parser.parse_args()
    rows = json.loads((HERE / 'playlist_270101_1145.json').read_text(encoding='utf-8'))
    page = build(rows)
    if args.verify:
        import re
        if args.out.read_text(encoding='utf-8') != page:
            raise ValueError('Current gallery differs from builder output.')
        links = [row['path'] for row in rows] + re.findall(r'href="([^#"]+)"', PAGE)
        missing = [p for p in links if not (HERE / p).is_file() or not (HERE / p).stat().st_size]
        if missing:
            raise FileNotFoundError(f'{len(missing)} missing or empty assets, beginning with {missing[:3]}')
        print(f'Verified playlist and {len(links)} nonempty local links.')
    else:
        with args.out.open('x', encoding='utf-8') as out:
            out.write(page)
        print(f'Wrote {args.out.name} with {len(rows)} clips in {len(CHAPTERS)} chapters.')


if __name__ == '__main__':
    main()

