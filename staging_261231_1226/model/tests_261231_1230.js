const fs=require('node:fs'), assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const core=html.split('<script id="viewer">')[1].split('/*UI*/')[0];
const src=html.split('<script id="viewer">')[1].split('</script>')[0];
new Function(src);
eval(core+`
const photos=['all','step','groove','throat','side','outlet','plan'];
const w=510,h=490;
const pixels=new Uint8ClampedArray(w*h*4);
let durations=0, frames=0;
for (let i=0;i<data.models.length;i++){
 const m=data.models[i],dr=new Drawing(m,data.blanks);
 const points=[];
 for (let phase=0;phase<360;phase++){
  const [y,z]=offsets(m,phase/360/m.hz);
  points.push([y,z]);
  if(m.beta) assert(Math.abs(z-1.25*Math.sin((phase-25)*d2r))<1e-7);
  else assert(Math.abs(y*y+z*z-2.4*2.4)<1e-7);
 }
 for(let k=0;k<photos.length;k++){
    view(photos[k]);pose.blanks=['all','throat'].includes(photos[k]);pose.seconds=.149;pose.drum=0;
    const t0=performance.now();
    dr.render(w,h,pixels);durations+=performance.now()-t0;frames++;
    let occupied=0;
    for(let j=0;j<dr.ids.length;j++)occupied+=dr.ids[j]>0?1:0;
    assert(occupied>6000,JSON.stringify([m.id,pose.view,occupied]));
    if(process.argv[3]==='--pictures'&&[0,1,2,3,5,9,10].includes(i))fs.writeFileSync('checks/'+i+'_'+k+'_261231_1230.rgba',pixels);
 }
 if (m.stage){
   const tray=dr.meshes.filter(o=>['stage','drive'].includes(o.k));
   assert(tray.length);
   pose.seconds=.027;pose.drum=240;dr.render(w,h,pixels);const init=tray[0].s.slice();pose.seconds+=.012;
   dr.render(w,h,pixels);
   const diff=Math.hypot(...tray[0].s.slice(0,3).map((x,i)=>x-init[i]))/dr.scale;
   const [a,b]=offsets(m,.027);
   const [u,v]=offsets(m,.039);
   const ratio=t=>tray[0].g===0?0:tray[0].g===1?1:coupling(m,t);
   assert(Math.abs(diff-Math.hypot(u*ratio(.039)-a*ratio(.027),v*ratio(.039)-b*ratio(.027)))<1e-6,JSON.stringify([m.id,diff,ratio(.027)]));
   if(m.trigger<0){
      [0,1,2,3,4,5].forEach(n=>assert(Math.abs(ratio(n/18)-(n===1?m.lever:0))<1e-9));
   }
   if(m.trigger>0){
      for(const angle of [0,224,232,240,248,256,360]){
        pose.drum=angle;
        const expected=angle===240?.8:Math.abs(angle-240)===8?.4:0;
        assert(Math.abs(ratio(.027)-expected)<1e-9);
      }
   }
 }
 console.log(m.id,m.open,m.g.length,m.lever);
}
console.log('Verified',frames,'views. Average milliseconds per panel:', (durations/frames).toFixed(2));
`);
