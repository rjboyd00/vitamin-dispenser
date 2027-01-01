const {JSDOM,VirtualConsole}=require('../../../build/ui/node_modules/jsdom');
const fs=require('node:fs'),path=require('node:path'),ok=require('node:assert/strict');
const get=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const src=get('../viewer_261231_1617.html');
const fixture=JSON.parse(get('checkout_261231_1627.json'));
const catalog=fixture.catalog;
const errors=[],requests=[];
const vc=new VirtualConsole();
vc.on('jsdomError',e=>{errors.push(e);console.error(e.message,e.cause?.stack)});
let image,lastTimer;
const dom=new JSDOM(src,{runScripts:'dangerously',url:'http://127.0.0.1:9876/?case=2074&design=line-wing&load=solo&round=24',virtualConsole:vc,beforeParse(w){
 Object.defineProperties(w.HTMLElement.prototype,{clientWidth:{get(){return 900}},clientHeight:{get(){return 540}}});
 w.requestAnimationFrame=f=>{lastTimer=f;return 1};w.cancelAnimationFrame=()=>{};
 w.HTMLCanvasElement.prototype.getContext=function(t){
  if(t!=='2d')return null;
  return {createImageData(x,y){return {data:new Uint8ClampedArray(x*y*4)}},putImageData(im){image=im.data},beginPath(){},lineTo(){},stroke(){}};
 };
 w.fetch=async req=>{
  requests.push(req);
  if(req==='/catalog')return {ok:true,json:async()=>catalog};
  const q=new URL(req,'http://127.0.0.1').searchParams;
  if(q.get('case')==='0')return {ok:false,json:async()=>({error:'Deliberate sample error'})};
  const data=structuredClone(fixture.output);
  if(requests.length>2){
    data.result.solver_code=-40;data.result.outcome='numerical';
    data.movie.frames=data.movie.frames.slice(0,16);data.saved=false;
  }
  return {ok:true,json:async()=>data};
 };
}});
const w=dom.window,d=w.document;
const $=id=>d.getElementById(id);
const change=(id,val,events='change')=>{$(id).value=String(val);$(id).dispatchEvent(new w.Event(events))};
const click=id=>$(id).click();
const angle=name=>d.querySelector('[data-angle="'+name+'"]').click();
const dump=name=>{ok(image&&image.length===900*540*4);fs.writeFileSync(path.join(__dirname,name+'_261231_1624.rgba'),image)};
const delay=()=>new Promise(r=>setTimeout(r,10));
(async()=>{
 await delay();
 console.log('First',requests,$('error').textContent,$('title').textContent,$('status').textContent);
 ok.equal($('error').textContent,'');
 ok.equal(requests.at(-1),'/movie?case=2074&design=line-wing&load=solo&round=24');
 ok.equal($('round').value,'24');ok.equal($('round').options.length,25);
 ok.equal($('round').selectedOptions[0].textContent,'Checkout, independent single pill');
 ok.match($('subtitle').textContent,/Checkout · independent single pill · Seed 80002074/);
 ok.match($('events').textContent,/No arrival at lip/);
 change('load','pile');ok.equal($('round').value,'0');ok.equal($('round').options.length,24);
 click('checkout');ok.equal($('load').value,'solo');ok.equal($('round').value,'24');
 change('design','line-brush');ok.equal($('round').value,'0');ok.equal($('round').options.length,24);
 click('checkout');ok.equal($('design').value,'line-wing');ok.equal($('round').value,'24');
 change('module','stairs');ok.equal($('round').value,'0');
 change('round',23);change('load','last2');ok.equal($('round').value,'23');
 click('checkout');ok.equal($('case').value,'2074');ok.equal($('module').value,'line');ok.equal($('round').value,'24');
 click('run');await delay();
 ok.equal(requests.at(-1),'/movie?case=2074&design=line-wing&load=solo&round=24');
 ok.match($('status').textContent,/Partial run/);ok.match($('events').textContent,/Numerical stop .-40./);
 ok.equal($('scrub').max,'15');
 click('reset');ok.equal($('case').value,'12519');ok.equal($('round').value,'0');ok.equal($('load').value,'pile');
 ok.equal(errors.length,0);
 console.log('PASS. Deep link, 24 seed rounds plus optional checkout, invalidation, estimated event and partial recording handling.');
 dom.window.close();
})().catch(e=>{console.error(e);process.exit(1)});
