"""Embed recorded poses, tablet meshes, and the collision assembly in a standalone local viewer."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
payload=json.loads((root/"complete_270101_1141.json").read_text())
assert len(payload["runs"])==3
for run in payload["runs"]:
    geoms=run["geoms"]
    count=len(run["frames"][0][1])
    assert {g["b"] for g in geoms}==set(range(count))
    assert all(len(f[1])==count and all(len(p)==7 for p in f[1])for f in run["frames"])
    assert all(f[0]<g[0]for f,g in zip(run["frames"],run["frames"][1:]))
    assert all(len(g["v"])>max(max(t)for t in g["f"]) for g in geoms)
html=r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vitamin dispenser · Motion study</title>
<style>
*{box-sizing:border-box}html{background:#edf1f3;color:#142f43;font:15px/1.45 system-ui,-apple-system,sans-serif}body{margin:0}
main{width:min(1450px,100%);padding:22px clamp(12px,3.5vw,58px);margin:auto}
h1,h2,p{margin:0}h1{font:500 clamp(29px,3.4vw,47px)/1.05 Georgia,serif;letter-spacing:-.03em}h2{font-size:20px;line-height:1.25;letter-spacing:-.025em}
#brand{display:flex;align-items:center;gap:11px;margin-bottom:14px;font-weight:730;letter-spacing:.15em;font-size:11px}
#brand svg{width:35px;height:35px;border-radius:9px;background:#123347}#brand span{border-left:1px solid #b5c2ca;padding-left:13px;color:#577184;font-weight:570}
header{display:flex;gap:15px;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;margin-bottom:22px}
header p{color:#4d6474;margin-top:8px}section{display:grid;grid-template-columns:minmax(0,1fr) 256px;border-radius:16px;overflow:hidden;background:#fff;border:1px solid #d7e1e6;box-shadow:0 12px 34px #19364f0a}
button,select{background:#fff;color:#14364b;border:1px solid #cfdde5;border-radius:9px;padding:8px 12px;font:600 13px/1.45 system-ui;cursor:pointer}
button:hover,select:hover{border-color:#718796}button[aria-pressed=true],button.active,#play{background:#163e54;border-color:#163e54;color:white}button:focus-visible,select:focus-visible,input:focus-visible,canvas:focus-visible{outline:3px solid #e1a03b;outline-offset:-2px}
select{max-width:100%}#choose{display:block;margin-top:5px;width:min(355px,79vw);padding:11px 14px;font-size:14px}
small,.label,label{font-weight:720;letter-spacing:.1em;font-size:10px;color:#587489;text-transform:uppercase}
.viewer{min-width:0}.toolbar{display:flex;align-items:center;gap:7px;flex-wrap:wrap;padding:12px 15px;border-bottom:1px solid #e6ebee}
.toolbar button{padding:7px 10px;font-size:12px}#cut{margin-left:auto}
#frame{position:relative;background:radial-gradient(ellipse at 50% 35%,#fff,#f0f4f6 85%);isolation:isolate;overflow:hidden}
canvas{width:100%;height:clamp(355px,min(49vh,43vw),700px);display:block;touch-action:none;cursor:grab}
canvas:active{cursor:grabbing}#compass,#gesture,#scale,#time{position:absolute;pointer-events:none;font-size:11px;color:#516b7a}
#time{top:15px;left:16px;display:flex;gap:8px;align-items:center;background:#ffffffdc;border:1px solid #dde7eb;border-radius:20px;padding:6px 10px;font-weight:640}
#time:before{content:"";display:inline-block;background:#109386;border-radius:50%;width:7px;height:7px}
#gesture{bottom:14px;left:17px}#scale{right:16px;bottom:16px;text-align:center;font-variant-numeric:tabular-nums}
#bar{height:5px;border:solid #708694;border-width:0 1px 1px}#zoom{position:absolute;right:14px;top:14px;display:grid;gap:4px}
#zoom button{background:#ffffffdd;font-size:17px;line-height:1;width:32px;height:32px;padding:0}
.transport{border-top:1px solid #e2e9ed;padding:17px 18px 18px}#line{display:flex;gap:11px;align-items:center;flex-wrap:wrap}
#play{min-width:84px}#clock{font:600 13px ui-monospace,monospace;font-variant-numeric:tabular-nums}#speed{margin-left:auto}
#strip{position:relative;margin:15px 0 0;display:flex;height:15px;align-items:center}
#scrub{appearance:none;display:block;height:6px;width:100%;background:#d9e3e9;border-radius:3px;margin:0;cursor:pointer;accent-color:#147d78}
#scrub::-webkit-slider-thumb{appearance:none;width:15px;height:15px;border-radius:50%;background:#0d726f;border:2px solid white;box-shadow:0 0 0 1px #066359}
#marks{display:flex;flex-wrap:wrap;margin-top:8px;gap:4px 12px}#marks button{font-weight:560;color:#336071;font-size:12px;border:0;padding:3px;background:transparent}
#marks button:hover{color:#096d68;text-decoration:underline}
aside{padding:20px 18px;background:#fafcfd;border-left:1px solid #e2e9ed;display:flex;flex-direction:column;gap:13px}
#explain{min-height:110px}#explain h2{margin:5px 0 7px}#desc,#runInfo,#asideNote{color:#456170;font-size:13px}
#runInfo{font:11px/1.65 ui-monospace,monospace;word-break:break-word}
#legend{display:grid;gap:4px}#legend button{display:flex;align-items:center;gap:10px;background:transparent;padding:6px 6px 6px 2px;border:1px solid transparent;text-align:left;border-radius:6px;font-size:13px;font-weight:530}
#legend i{display:block;width:11px;height:11px;border-radius:3px}#legend button:hover,#legend button.on{background:#e5eef2;border-color:#cadce4;color:#123346}
#asideNote{margin-top:auto;font-size:12px;padding-top:9px;border-top:1px solid #e2e9ed}
footer{padding:14px 3px;max-width:1120px;font-size:12px;color:#537080;line-height:1.6}
@media(max-width:880px){section{grid-template-columns:1fr}aside{border-left:0;border-top:1px solid #dce7ed}#explain{min-height:0}#legend{grid-template-columns:repeat(auto-fill,minmax(152px,1fr))}canvas{height:clamp(310px,62vw,455px)}main{padding-top:14px}#runInfo{max-width:100%}#marks{gap:1px 7px}#gesture{max-width:60%}#speed{min-width:50px}#line{gap:6px}#clock{font-size:11px}.toolbar{gap:3px;padding:9px}.toolbar button{padding:6px}}
</style></head><body><main>
<div id="brand"><svg viewBox="0 0 34 34" aria-hidden="true"><path d="M6 23h6v-6h6v-6h8" stroke="#6fd4c7" stroke-width="3" fill="none"/><path d="M15 25h5v-6h7" stroke="#ffad4c" stroke-width="3" fill="none"/><circle cx="10" cy="10" r="3.2" fill="#fff"/></svg>OPEN DISPENSER <span>MECHANISM STUDY</span></div>
<header><div><h1>Walking stair feeder</h1><p>Follow a triangular tablet from the staggered stairs to the sliding floor.</p></div>
<div><label for="choose">Recorded trial</label><select id="choose"></select></div></header>
<section><div class="viewer">
<div class="toolbar"><button data-view="0">Overview</button><button data-view="1">Stairs</button><button data-view="2">Roller</button><button data-view="3">Pocket</button><button data-view="4">Inlet</button><button id="cut" aria-pressed="true">Cutaway on</button></div>
<div id="frame"><canvas id="model" tabindex="0" aria-label="Three-dimensional simulation. Drag to orbit, scroll to zoom, and use the arrow keys to step through time."></canvas>
<div id="time"></div><div id="zoom"><button id="plus" aria-label="Zoom in">+</button><button id="minus" aria-label="Zoom out">−</button><button id="home" aria-label="Reset camera">⌂</button></div>
<span id="gesture">Drag to orbit · Scroll to zoom · Shift + drag to pan</span><div id="scale">10 mm<div id="bar"></div></div></div>
<div class="transport"><div id="line"><button id="play">▶ Play</button><button id="restart" aria-label="Return to beginning">↶</button><span id="clock"></span>
<select id="speed" aria-label="Playback speed"><option value=".08">0.08×</option><option value=".25" selected>0.25×</option><option value=".5">0.5×</option><option value="1">1×</option></select></div>
<div id="strip"><input type="range" id="scrub" min="0" step="1" value="0" aria-label="Time in simulation"></div><div id="marks"></div></div></div>
<aside><div id="explain"><small>Current phase</small><h2 id="phase"></h2><p id="desc"></p></div>
<div><small>Select a part to highlight</small><div id="legend"></div></div>
<div><small>Simulation record</small><div id="runInfo"></div></div><div id="asideNote">The cutaway hides selected guide walls, shields, and the inlet shell to reveal the feed path. These parts remain active in the simulation.</div></aside></section>
<footer>Rigid-body simulation · Recorded poses in millimeters. The roller and rails move independently of the camera. The model depicts contact surfaces. Hardware mounts, motors, and sensor electronics are omitted. The trials are examples and do not establish dispensing reliability.</footer>
<script>
const data=__PAYLOAD__;
const $=id=>document.getElementById(id),canvas=$('model'),ctx=canvas.getContext('2d');
const parts=[
['Triangle tablets','#e8ae2d'],['Left stair rail','#009889'],['Right stair rail','#df762e'],['Stationary fingers','#5c7890'],['Orienting roller','#be3762'],['Holdback & blade','#7357b1'],['Sliding floor','#267bb8'],['Jaws & end stop','#39546c'],['Track & guide walls','#97aeba'],['Inlet & covers','#8196ac']];
const views=[[0,-9,19,-.27,.78,165,87],[0,-44,20,-.30,.84,83,53],[0,12,17,-.37,.89,74,53],[0,41,5,-.31,.62,49,38],[0,-34,113,-.44,.25,140,297]];
let run,stamp,idx,items,active=-1,cut=true,camera,focused=0,playing=false,raf=0,animT,animStart,frameW=0,frameH=0,img,pixels,zbuf,pids,scale=1;
const clamp=(a,min,max)=>Math.max(min,Math.min(max,a));
function part(g){let b=g.b,n=g.name||'';if(b>=12)return 0;if(b===2||b===3)return b-1;
 if(b===0&&/^(finger|prong)/.test(n))return 3;
 if(b===11)return 4;if(b===5||b===6)return 5;if(b===7)return 6;if(b===8||b===9||b===10)return 7;
 if(b===4&&n!=='roof'||b===0&&/^(ramp|spine|fence|v_)/.test(n))return 8;return 9}
function setupGeometry(g,k){
 const name=g.name||'',id=part(g),p=parts[id][1],rgb=[1,3,5].map(i=>parseInt(p.slice(i,i+2),16));
 const l=g.v.length;
 return {...g,name,id,rgb,k:k+1,project:new Float32Array(3*l),shell:g.b===0&&g.group===0};
}
function configure(){
 const w=Math.max(320,canvas.clientWidth),h=Math.max(260,canvas.clientHeight);
 const ss=Math.min(1.6,Math.sqrt(980000/(w*h)));
 frameW=canvas.width=Math.round(w*ss);frameH=canvas.height=Math.round(h*ss);
 img=ctx.createImageData(frameW,frameH);pixels=new Uint32Array(img.data.buffer);
 zbuf=new Float32Array(frameW*frameH);pids=new Int16Array(frameW*frameH);
}
function tri(a,i,j,k,c,tag,partID){
 i*=3;j*=3;k*=3;
 const ax=a[i],ay=a[i+1],az=a[i+2],bx=a[j],by=a[j+1],bz=a[j+2],cx=a[k],cy=a[k+1],cz=a[k+2];
 const l=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),r=Math.min(frameW-1,Math.floor(Math.max(ax,bx,cx)));
 const t=Math.max(0,Math.ceil(Math.min(ay,by,cy))),b=Math.min(frameH-1,Math.floor(Math.max(ay,by,cy)));
 if(l>r||t>b)return;
 const u=bx-ax,v=by-ay,w=bz-az,m=cx-ax,n=cy-ay,o=cz-az,det=u*n-v*m;
 if(Math.abs(det)<1e-6)return;
 const nx=(v*o-w*n)/det,ny=(w*m-u*o)/det,inv=1/Math.hypot(nx,ny,1);
 let bright=.66+.39*Math.max(0,(-.38*nx-.64*ny+.66)*inv)+.09*Math.pow(Math.max(0,(-.21*nx-.31*ny+.92)*inv),18);
 let color=[c[0]*bright,c[1]*bright,c[2]*bright];
 if(active>=0&&partID!==active)color=color.map((f,i)=>f*.23+[165,184,194][i]*.77);
 const val=(255<<24)|(clamp(color[2],0,255)<<16)|(clamp(color[1],0,255)<<8)|(clamp(color[0],0,255)|0);
 const dx=n/det,dy=-m/det,ex=-v/det,ey=u/det;
 for(let y=t;y<=b;y++){
   let d=(l-ax)*dx+(y-ay)*dy,e=(l-ax)*ex+(y-ay)*ey,s=y*frameW+l;
   for(let x=l;x<=r;x++,d+=dx,e+=ex,s++){
    if(d<-.00001||e<-.00001||d+e>1.00001)continue;
    const z=az+d*w+e*o;
    if(z>zbuf[s]){zbuf[s]=z;pixels[s]=val;pids[s]=tag}
   }
 }
}
function render(){
 if(!img)configure();
 pixels.fill(0);zbuf.fill(-1e9);pids.fill(0);
 let [X,Y,Z,a,e,w,h,zoom]=camera;
 const ca=Math.cos(a),sa=Math.sin(a),ce=Math.cos(e),se=Math.sin(e);
 scale=Math.min(frameW/w,frameH/h)*zoom;
 $('bar').style.width=(10*scale*canvas.clientWidth/frameW)+'px';
 const poses=run.frames[idx][1];
 for(let g of items){
  if(cut){
    if(g.id===9)continue;
    if((g.name.startsWith('guide')||g.name.startsWith('ramp_')||g.name==='v_82'||g.name==='v_72')&&
      (g.name.startsWith('guide')?(g.name.includes('-')?ca<0:ca>0):(ca>=0?g.name==='ramp_6'||g.name==='v_82':g.name==='ramp_5'||g.name==='v_72')))continue;
    if(g.b===(ca>=0?9:8))continue;
  }
  const pose=poses[g.b];
  const [px,py,pz,q,x,y,z]=pose;
  if(g.b>=12 && (Math.abs(px)>50||py< -130||pz< -40))continue;
  const R00=1-2*(y*y+z*z),R01=2*(x*y-q*z),R02=2*(x*z+q*y),R10=2*(x*y+q*z),R11=1-2*(x*x+z*z),R12=2*(y*z-q*x),R20=2*(x*z-q*y),R21=2*(y*z+q*x),R22=1-2*(x*x+y*y);
  const p=g.project;
  for(let i=0;i<g.v.length;i++){
   const v=g.v[i],xx=v[0],yy=v[1],zz=v[2];
   const A=R00*xx+R01*yy+R02*zz+px-X,B=R10*xx+R11*yy+R12*zz+py-Y,C=R20*xx+R21*yy+R22*zz+pz-Z,D=ca*A+sa*B;
   p[3*i]=frameW/2+scale*(ca*B-sa*A);
   p[3*i+1]=frameH*.51-scale*(ce*C-se*D);
   p[3*i+2]=scale*(ce*D+se*C);
  }
  for(const f of g.f)tri(p,f[0],f[1],f[2],g.rgb,g.k,g.id)
 }
 for(let i=frameW+1;i<pixels.length-frameW-1;i++){
  const id=pids[i];if(!id)continue;
  let shade=0;
  if(pids[i+1]!==id||pids[i-1]!==id||pids[i+frameW]!==id||pids[i-frameW]!==id)shade=34;
  if(zbuf[i]+3<zbuf[i+3]||zbuf[i]+5<zbuf[i+3*frameW])shade+=17;
  if(shade){let j=i*4;img.data[j]-=shade;img.data[j+1]-=shade;img.data[j+2]-=shade}
 }
 ctx.putImageData(img,0,0);
}
function seek(ms){
 const frames=run.frames,L=frames.length;
 ms=clamp(ms,frames[0][0],frames[L-1][0]);
 let low=0,high=L-1;
 while(low<high){const mid=(low+high)>>1;if(frames[mid][0]<ms)low=mid+1;else high=mid}
 idx=low>0&&ms-frames[low-1][0]<frames[low][0]-ms?low-1:low;
 stamp=frames[idx][0];const end=frames[L-1][0],tr=run.trigger,d=stamp-tr;
 $('clock').textContent=(stamp/1000).toFixed(3)+' / '+(end/1000).toFixed(3)+' s';
 $('scrub').value=stamp;$('scrub').style.background='linear-gradient(90deg,#157f7a '+100*stamp/end+'%,#d9e3e9 0)';
 let phase,desc;
 if(stamp<800){phase='Settling';desc='The tablets drop into the trough. The staircase starts after 0.8 seconds.'}
 else if(tr<0&&stamp>=end-250){phase='Guide stall';desc='The lead tablet remains upstream of the pocket when the feed interval ends. The floor stays closed.'}
 else if(tr<0||d<0){phase='Walking feed';desc='The two rails alternate, moving tablets toward the fixed fingers. A rotating roller helps orient them in the guide.'}
 else if(d<240){phase='Pocket detected';desc='The drive brakes. The holdback pad moves upstream to keep the next tablet out of the pocket.'}
 else if(d<360){phase='Gate check';desc='The blade closes behind the leading tablet. The floor stays in place during the check.'}
 else if(d<450){phase='Floor retracts';desc='The two jaws move apart, the stop pulls back, and the sliding floor opens.'}
 else {phase='Outlet';desc='The tablet drops through the open pocket. This recording ends before the mechanism resets.'}
 $('time').textContent=$('phase').textContent=phase;$('desc').textContent=desc;
 render()
}
function pause(){playing=false;cancelAnimationFrame(raf);$('play').textContent='▶ Play'}
function tick(t){
 if(!playing)return;
 const when=animStart+(t-animT)*Number($('speed').value);
 seek(when);
 if(when>=Number($('scrub').max))pause();else raf=requestAnimationFrame(tick)
}
function play(){if(playing){pause();return}
 if(stamp>=Number($('scrub').max))seek(0);
 playing=true;animT=performance.now();animStart=stamp;$('play').textContent='Ⅱ Pause';raf=requestAnimationFrame(tick)}
function setView(i){
 focused=i;camera=views[i].concat([1]);document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('active',Number(b.dataset.view)===i));
 if(i===4)cut=false;else if(i===0)cut=true;refresh();
}
function refresh(){$('cut').textContent=cut?'Cutaway on':'Cutaway off';$('cut').setAttribute('aria-pressed',cut);render()}
function loadRun(n){
 const prior=run;pause();run=data.runs[n];items=run.geoms.map(setupGeometry);
 const end=run.frames[run.frames.length-1][0];
 $('scrub').max=end;
 $('runInfo').textContent=run.id.replaceAll('_',' ')+' · '+(run.outcome==='strict'?'One confirmed exit':'Guide timeout');
 $('marks').replaceChildren();
 let t=run.trigger;
 const stops=[['Drop',0],['Walk',800],...(t>0?[['Approach',t-80],['Capture',t+100],['Blade',t+300],['Release',t+385]]:[]),['End',end]];
 for(const [title,ms] of stops){let b=document.createElement('button');b.textContent=title;b.onclick=()=>{pause();seek(ms)};$('marks').append(b)}
 let initial=prior&&prior.id===run.id?stamp:(t>0?t-70:end);
 if(!camera)camera=views[0].concat([1]);
 seek(initial);
}
function zoom(f){camera[7]=clamp(camera[7]*f,.37,4);render()}
let down=null;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);down=[e.clientX,e.clientY,e.shiftKey||e.button!==0]};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>down=null;
canvas.onpointermove=e=>{
 if(!down)return;
 const dx=e.clientX-down[0],dy=e.clientY-down[1];down[0]=e.clientX;down[1]=e.clientY;
 if(down[2]){
  const a=camera[3],b=camera[4],d=frameW/canvas.clientWidth/scale;
  camera[0]+=d*(dx*Math.sin(a)-dy*Math.sin(b)*Math.cos(a));camera[1]-=d*(dx*Math.cos(a)+dy*Math.sin(b)*Math.sin(a));camera[2]+=d*dy*Math.cos(b);
 }else{camera[3]-=dx*.009;camera[4]=clamp(camera[4]+dy*.009,-1.45,1.56)}
 render()
};
canvas.oncontextmenu=e=>e.preventDefault();canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0018))};
canvas.onkeydown=e=>{if(e.code==='Space'){e.preventDefault();play()}
 else if(e.code==='ArrowLeft'||e.code==='ArrowRight'){e.preventDefault();pause();seek(run.frames[clamp(idx+(e.code==='ArrowRight'?1:-1),0,run.frames.length-1)][0])}};
$('play').onclick=play;$('restart').onclick=()=>{pause();seek(0)};
$('scrub').oninput=e=>{pause();seek(+e.target.value)};
$('speed').onchange=()=>{animStart=stamp;animT=performance.now()};
$('home').onclick=()=>setView(0);$('plus').onclick=()=>zoom(1.25);$('minus').onclick=()=>zoom(.8);
$('cut').onclick=()=>{cut=!cut;refresh()};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>setView(+b.dataset.view));
data.runs.forEach((r,i)=>{const o=document.createElement('option');o.value=i;o.textContent=r.name+' · '+(r.outcome==='strict'?'One exit':'Stalled');$('choose').append(o)});
$('choose').onchange=()=>loadRun(+$('choose').value);
parts.forEach(([label,color],i)=>{
 const b=document.createElement('button'),dot=document.createElement('i');dot.style.background=color;b.append(dot,document.createTextNode(label));
 b.onclick=()=>{active=active===i?-1:i;Array.from($('legend').children).forEach((p,j)=>p.classList.toggle('on',active===j));
 if(active===9){setView(4)}else if(focused===4){setView(0)}else render()};$('legend').append(b)
});
window.onresize=()=>{configure();render()};loadRun(0);setView(0);
</script></body></html>'''
s=json.dumps(payload,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
dest=root/'viewer_270101_1141.html'
with dest.open('x')as out:out.write(html.replace('__PAYLOAD__',s))
print(dest,dest.stat().st_size)

