const {JSDOM}=require('jsdom'), fs=require('node:fs'), assert=require('node:assert/strict');
const dom=new JSDOM(fs.readFileSync(process.argv[2],'utf8'),{runScripts:'dangerously'}), win=dom.window;
const $=k=>win.document.getElementById(k);
function query(v){$('query').value=v;$('query').dispatchEvent(new win.Event('input'))}
assert.match($('title').textContent,/Beetroot I1/);
assert.equal(win.eval('rows.length'),12684);
assert.equal(win.eval('rows.filter(r=>r[4]==="LTW").length'),1061);
assert.ok(win.eval("rows.every(r => r[7].slice(0,3).every((s,j)=>steps[j].includes(s[2])) && r[6].every(k=>images[k]?.length>4))"));
for(let q of ['fish oil','case 12519','mesh 10','dapagliflozin','sertraline','ezetimibe','2074','row 4006','473','131','10453','12506','case 12716','12683','0']){
 query(q);assert.ok($('results').children.length>0,q);
 for(let i=0;i<5;i++){
    $('family').selectedIndex=i;$('family').dispatchEvent(new win.Event('change'));
    assert.equal($('picture').querySelectorAll('polygon').length,2);
    assert.ok(!/NaN|undefined/.test($('picture').innerHTML+$('details').textContent));
    assert.equal($('number').querySelectorAll('b').length,3);
    if(i<3)assert.equal($('steps').querySelectorAll('.chosen').length,1);
    if(q==='2074'&&i===0)assert.deepEqual([...$('number').querySelectorAll('b')].map(b=>b.textContent),['9.70','9.70','5.80']);
 }
}
query('not-an-entry');assert.ok(!$('results').children.length);
for(let b of $('quick').children)b.click();
assert.match($('case').textContent,/Row 10453/);
console.log('Passed 15 searches × 5 designs, empty results, 6 shortcuts, and outline and stop checks for all rows.');
