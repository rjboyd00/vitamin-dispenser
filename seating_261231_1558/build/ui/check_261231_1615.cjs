// Test the actual offline HTML. jsdom has no decoder. Supply a controllable media clock.
const {JSDOM,VirtualConsole}=require('jsdom');
const fs=require('node:fs'), path=require('node:path'), url=require('node:url');
const ok=require('node:assert/strict');
const html=path.resolve(process.argv[2]);
const src=fs.readFileSync(html,'utf8');
ok(!/(?:EXPORT_LINKS|RUN_COUNT|DATA_ROWS|STUDY_STATUS)/.test(src));
const errors=[];
const vc=new VirtualConsole();
vc.on('jsdomError',e=>{errors.push(e);console.error(e.message,e.cause?.stack)});
const dom=new JSDOM(src,{runScripts:'dangerously',url:url.pathToFileURL(html).href,virtualConsole:vc,
 beforeParse(window){
  const proto=window.HTMLMediaElement.prototype;
  const event=(m,name)=>m.dispatchEvent(new window.Event(name));
  Object.defineProperties(proto,{
    paused:{get(){return !this._playing}},ended:{get(){return !!this._ended}},
    duration:{get(){return 21.04}},readyState:{get(){return this._ready||0}},
    currentTime:{get(){return this._clock||0},set(v){this._clock=v;this._ended=false}},
  });
  Object.assign(proto,{
    play(){this._playing=true;event(this,'play');return Promise.resolve()},
    pause(){this._playing=false;event(this,'pause')},
    load(){this._ready=0;this._clock=0;this._ended=false;this._playing=false},
    receive(){this._ready=1;event(this,'loadedmetadata')},
    done(){this._playing=false;this._ended=true;event(this,'ended')},
  });
 }});
const w=dom.window,d=w.document;
const get=id=>d.getElementById(id),one=selector=>d.querySelector(selector),all=selector=>[...d.querySelectorAll(selector)];
const stage=name=>one('[data-stage="'+name+'"]').click();
const change=(id,val)=>{get(id).value=val;get(id).dispatchEvent(new w.Event(id==='query'?'input':'change'))};
const key=k=>d.body.dispatchEvent(new w.KeyboardEvent('keydown',{key:k,bubbles:true}));
const rows=JSON.parse(get('catalog').textContent);
const A=get('movieA'),B=get('movieB');
const current=movie=>rows.find(r=>r.file===movie.getAttribute('src'));
const local=p=>fs.existsSync(path.join(path.dirname(html),p));
const films=new Set(rows.map(r=>r.file));
ok.equal(films.size,rows.length);
for(const f of films)ok(local(f),f);
for(const link of all('a[href]'))ok(local(link.getAttribute('href')),link.href);
ok.equal(rows.filter(r=>r.stage==='Archive').length,57);
ok.equal(rows.filter(r=>r.stage==='Replay').length,6);
ok.equal(rows.filter(r=>r.stage==='Screen').length,576);
if(path.basename(html).startsWith('preview'))ok.equal(rows.length,639);else ok.equal(rows.length,1695);
ok.equal(current(A).arm,'Stock · bare');
ok.equal(current(B).arm,'Stock · spring');
ok.equal(current(A).identity,current(B).identity);
ok.equal(all('#laneA .turns button').length,8);
const checkPair=()=>{
 ok(current(A).identity);
 for(const opt of all('#compare option').slice(1)){
  const r=rows[Number(opt.value)];
  ok.equal(current(A).identity,r.identity);
  ok.notEqual(current(A).file,r.file);
 }
};
checkPair();
if(one('[data-stage=Holdout]')){
 ok.equal(all('#compare option').length,8);
 const finer=all('#compare option').find(o=>o.textContent.includes('Finer step'));
 ok(finer);change('compare',finer.value);ok.equal(current(B).ms,5);checkPair();
}
stage('Screen');
ok.equal(all('#compare option').length,12);
ok.equal(all('.entry').length,36);
get('pageNext').click();ok.match(get('resultCount').textContent,/37–72/);
get('pagePrev').click();
change('query','155941 crest');
ok.equal(all('.entry').length,3);
ok.equal(get('sub').textContent.endsWith('1 of 3'),true);
checkPair();
change('arm','Crest · spring');
ok.equal(all('.entry').length,1);
change('query','fictional run');
ok.equal(get('empty').hidden,false);
ok.equal(A.getAttribute('src'),null);
get('clear').click();ok(get('empty').hidden);
change('profile','BG1');
ok.equal(current(A).profile,'BG1');
change('flag','Force warning');
ok(current(A).flags.includes('Force warning'));
get('reset').click();
change('flag','Stall');
ok.equal(current(A).turns.at(-1)[1],'Stall');
ok.equal(all('#laneA .turns button:disabled').length,8-current(A).turns.length);
change('flag','All 8 passed');
ok.equal(current(A).score,8);
stage('Screen');
change('query','155941 stock');
A.receive();B.receive();
one('#laneA .turns button:nth-child(2)').click();
for(const v of [A,B])ok(Math.abs(v.currentTime-(Math.ceil(current(v).turns[1][0]*50)/50+.001))<1e-5);
const pos=A.currentTime;
get('nextFrame').click();ok(Math.abs(A.currentTime-pos-.02)<1e-6);
key('[');ok(Math.abs(A.currentTime-pos)<1e-6);
key('3');ok.equal(get('timingLabel').textContent,'Turn 3');
get('close').click();const t=A.currentTime;
get('before').click();ok(A.currentTime<=t-.23);
get('after').click();ok(Math.abs(A.currentTime-t-.2)<1e-6);
get('restart').click();ok.equal(A.currentTime,0);ok.equal(B.currentTime,0);
change('rate','.25');ok.equal(B.playbackRate,.25);
get('play').click();ok(!A.paused&&!B.paused);
key(' ');ok(A.paused&&B.paused);
change('compare','');ok(get('laneB').hidden);
change('compare',all('#compare option')[1].value);ok(!get('laneB').hidden);checkPair();
A.receive();B.receive();
get('auto').checked=true;
const first=A.src;
get('play').click();
A.done();ok.equal(A.src,first);
B.done();ok.notEqual(A.src,first);
ok(!A.paused&&!B.paused);
get('prev').click();ok.equal(A.src,first);
stage('Replay');ok(get('picker').hidden);ok.match(get('laneA').textContent,/unscored/);
stage('Archive');ok.equal(get('laneB').hidden,true);ok(get('timing').hidden);ok(get('profile').hidden);
get('showcase').click();ok(A.src.endsWith('one_capsule_261231_1451.mp4'));ok(!A.paused);
stage('All runs');ok.equal(get('query').value,'');ok(get('resultCount').textContent.endsWith((rows.length-57).toLocaleString('en-US')));
stage('Screen');change('query','155941 crest spring');
key('2');A.receive();B.receive();
ok(A.currentTime>2&&B.currentTime>2);
ok.equal(errors.length,0);
console.log('PASS',rows.length,'files, stage/flag/profile/search filters, 12-way matching, turn cues, delayed metadata, playback, frame steps, auto-next, and archive.');
dom.window.close();
