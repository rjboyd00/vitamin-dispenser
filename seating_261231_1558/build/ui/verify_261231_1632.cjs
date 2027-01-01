const {JSDOM}=require('jsdom'),assert=require('node:assert/strict'),fs=require('fs');
const digest=new JSDOM(fs.readFileSync(process.argv[2],'utf8'),{runScripts:'dangerously',url:'file:///checkout.html'});
const doc=digest.window.document;
const field=id=>doc.getElementById(id);
assert.equal(field('rows').children.length,24);
assert(field('position').textContent.includes('12,717'));
field('next').click();assert(field('position').textContent.startsWith('25'));
field('term').value='Fish oil';field('term').oninput();
assert([...field('rows').querySelectorAll('a')].some(a=>a.href.endsWith('case=3661&design=line-wing&load=solo&round=24')));
field('issue').value='pocket';field('issue').oninput();
console.log('Fish oil seat failures',field('position').textContent);
field('term').value='';field('term').oninput();field('issue').value='pass';field('issue').oninput();
assert(field('position').textContent.includes('1,998'));
field('shape').value='capsule';field('shape').oninput();
assert(field('position').textContent.includes('778'));
async function check(){
 const raw=await (await fetch('http://127.0.0.1:8769/status')).text();
 const status=new JSDOM(raw,{runScripts:'dangerously',url:'http://127.0.0.1:8769/status'}).window.document;
 const visible=()=>status.querySelectorAll('tbody tr:not([hidden])').length;
 assert.equal(visible(),232);
 const stage=status.getElementById('stage'),load=status.getElementById('load');
 stage.value='hopper';stage.onchange();assert.equal(visible(),28);
 load.value='mixed';load.onchange();assert.equal(visible(),7);
 console.log('checkout and progress filters pass');
}
check().catch(e=>{console.error(e);process.exit(1)});
