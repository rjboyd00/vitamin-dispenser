// Exercise the generated control handlers and actual pixel renderer without launching a browser.
const fs=require('node:fs');
const assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const script=html.split('<script id="viewer">')[1].split('</script>')[0];
const elements=new Map();
class Element{
  constructor(){
    this.id='';this.children=[];this.entries=new Map();this.style={};this.dataset={};
    this.clientWidth=350;this.clientHeight=330;
    this.classList={add(){},remove(){}};
    this.attrs={};
  }
  cloneNode(){return new Element()}
  querySelector(name){if(!this.entries.has(name))this.entries.set(name,new Element());return this.entries.get(name)}
  add(x){this.children.push(x)}
  append(x){this.add(x)}
  appendChild(x){this.add(x)}
  setAttribute(a,b){this.attrs[a]=b}
  setPointerCapture(){}
  getContext(){
    return {createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),putImageData:img=>{
      assert(img.data.some((a,i)=>i%4===3&&a),'canvas had no pixels');
      this.last=img.data;
    }};
  }
}
for(let [,name] of html.matchAll(/\bid="([^"]+)"/g))elements.set(name,new Element());
const paired=[];
for(let [,name] of html.matchAll(/\bdata-name="([^"]+)"/g)){const a=new Element();a.dataset.name=name;elements.get('views').add(a)}
for(let [,pair] of html.matchAll(/\bdata-pair="([^"]+)"/g)){const a=new Element();a.dataset.pair=pair;paired.push(a)}
elements.get('card').content={firstElementChild:new Element()};
const document={getElementById:name=>elements.get(name),createElement:()=>new Element(),addEventListener(){},querySelectorAll:()=>paired};
const window={addEventListener(){},location:{hash:''}},devicePixelRatio=1,Option=class{constructor(s,i){this.label=s;this.value=i}};
let pending;
function requestAnimationFrame(f){pending=f}
eval(script+`
assert.strictEqual(panels.length,2);
let now=1;
const tick=()=>{if(pending){const f=pending;pending=null;f(now+=50)}};
tick();
for(const b of paired){
 if(b.hidden)continue;
 b.onclick();tick();tick();
 assert.deepEqual(panels.map(p=>p.m.id),b.dataset.pair.split(',').map(n=>data.models[n].id));
}
$('reset').onclick();tick();assert(!playing);
for(let i=0;i<data.models.length;i++){
 const pick=panels[0].find('.pick');
 pick.value=i;pick.onchange();tick();assert.strictEqual(panels[0].m.id,data.models[i].id);
}
for(const b of $('views').children){b.onclick();tick();assert.strictEqual(pose.view,b.dataset.name)}
for(const key of ['stage','blanks','supports','bottle'])for(const item of [false,true]){
 $(key).onchange({target:{checked:item}});tick();assert.strictEqual(pose[key],item);
}
for(const i of [2,0,1]){$('shell').onchange({target:{value:i}});tick()}
$('time').oninput({target:{value:456}});tick();assert.strictEqual(pose.seconds,.456);
$('drum').oninput({target:{value:240}});tick();assert.strictEqual(pose.drum,240);
$('zoom').oninput({target:{value:1.5}});tick();assert.strictEqual(pose.zoom,1.5);
const c=panels[0].canvas;
const evt={clientX:35,clientY:19,shiftKey:false,button:0,pointerId:1};
c.onpointerdown(evt);c.onpointermove({...evt,clientX:111});tick();c.onlostpointercapture();
c.onwheel({preventDefault(){},deltaY:24});tick();
$('play').onclick();tick();tick();assert(playing);
$('reset').onclick();tick();assert(!playing&&pose.seconds===0&&pose.zoom===1);
console.log('Paired selectors, camera presets, layers, rails, drum, and reset passed in the simulated DOM.');
`);
