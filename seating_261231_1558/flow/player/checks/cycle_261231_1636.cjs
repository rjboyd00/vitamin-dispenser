const {JSDOM,VirtualConsole}=require('../../../build/ui/node_modules/jsdom');
const fs=require('node:fs'),path=require('node:path'),ok=require('node:assert/strict');
const get=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const src=get('../viewer_261231_1617.html').replace('start();\n</script>', 'window.cameraObj=()=>view;start();\n</script>');
const catalog=JSON.parse(get('catalog_261231_1623.json'));
catalog.designs.unshift('line-wing');
const errors=[],requests=[];
const vc=new VirtualConsole();
vc.on('jsdomError',e=>{errors.push(e);console.error(e.message,e.cause?.stack)});
let image,lastTimer;
const dom=new JSDOM(src,{runScripts:'dangerously',url:'http://127.0.0.1:9876/?case=2074&design=line-wing&load=pile&round=0',virtualConsole:vc,beforeParse(w){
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
  const data=JSON.parse(get('cycle_261231_1635.json'));
  data.saved=requests.length===2;
  return {ok:true,json:async()=>data};
 };
}});
const w=dom.window,d=w.document;
const $=id=>d.getElementById(id);
const change=(id,val,events='change')=>{$(id).value=String(val);$(id).dispatchEvent(new w.Event(events))};
const click=id=>$(id).click();
const angle=name=>d.querySelector('[data-angle="'+name+'"]').click();

setTimeout(()=>{
 const v=w.cameraObj();ok(v&&v.data);
 const colors=[0xffba33,0x6cf2cd,0xff8b79,0xf8f5f1,0xc4a4ff];
 for(let j=0;j<2;j++){
  const file=fs.openSync(path.join(__dirname,'cycle'+j+'_261231_1636.bin'),'wx');
  v.w=j?510:730;v.h=500;v.software.resize(v.w,v.h);
  if(!j){
   v.frameBox=()=>[[-16,-74,-38],[16,17,79]];v.azimuth=.45;v.elevation=.46;
  }else{
   v.frameBox=()=>[[-26,-21,-40],[26,21,42]];v.azimuth=Math.PI/2;v.elevation=0;
  }
  for(const obj of v.meshes){
    const p=obj.userData.part;
    if(p.role==='pill')obj.material.color.setHex(colors[v.data.items.findIndex(z=>z.body===p.body)]);
    if(j){if(!['rotor','disc','cheek','support','pill'].includes(p.role))obj.visible=false;
      else if(p.role==='disc')obj.visible=false;
      else if(p.role==='rotor')obj.material.opacity=.42;
      else if(p.role==='cheek')obj.material.opacity=.44;
    }
  }
  for(let k=0;k<267;k++){
    v.frame=k;v.draw();
    fs.writeSync(file,image);
  }
  console.log(j,v.ppmm);fs.closeSync(file);
 }
 dom.window.close()
},80)
