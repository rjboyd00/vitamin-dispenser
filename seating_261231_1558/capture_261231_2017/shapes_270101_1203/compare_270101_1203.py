from pathlib import Path
import csv,json,gzip,subprocess
D=Path(__file__).resolve().parent
rows=json.loads((D/'trials_270101_1203.json').read_text())
catalog={int(x['id']):x for x in csv.DictReader(open(D.parents[1]/'library/geometry_261231_1610.csv'))}
with gzip.open(D.parent/'tipping_270101_1132/rollers_270101_1135.csv.gz','rt')as f:
 before={x['tag']:x for x in csv.DictReader(f)if x['variant']=='long'and x['cmd']=='1'}
with gzip.open(D/'commands_270101_1203.json.gz','rt')as f:commands=json.load(f)
for r,cmds in zip(rows,commands,strict=True):
    i=r['case'];meta=catalog.get(i)
    raw=json.load(gzip.open(D/r['coast_path'].replace('.mp4','.json.gz'),'rt'))
    v=next(z['v']for z in raw['geoms']if z['b']==12)
    size=sorted([round(max(x)-min(x),3)for x in zip(*v)],reverse=True)
    if meta:
        assert meta['geometry_proxy']=='1'and meta['shape']==r['shape']
        assert all(abs(float(meta[k])-a)<.01 for k,a in zip(('length_mm','width_mm','thickness_mm'),size))
    r.update(dimensions_mm=' × '.join(f'{a:g}'for a in size),model='Catalog shape proxy'if meta else 'Synthetic stress shape',mass='Proxy mass'if not meta or meta['mass_proxy']=='1'else 'Catalog mass')
    for key,record in [('coast',cmds[0]),('long',before[r['tag']])]:
        assert r['tag']==record['tag'] and str(record['outcome'])==r[key+'_outcome']
        for col in ('confirmed','through','screen'):assert int(record[col])==r[key+'_'+col]
        r[key+'_accepted']=int(record['drive_ok'])
        movie=(D/r[key+'_path'])
        p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=nb_frames,nb_read_frames,r_frame_rate','-of','json',str(movie)],capture_output=True,text=True,check=True)
        s=json.loads(p.stdout)['streams'][0]
        assert not p.stderr and s['r_frame_rate']=='20/1'and int(s['nb_read_frames'])==int(s['nb_frames'])==r[key+'_last_ms']//15+1
with (D/'pairs_270101_1203.csv').open('w')as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('44 clips checked',len(rows),flush=True)
template="""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>22 pill shapes • Two feeder designs</title>
<style>
*{box-sizing:border-box}body{font:16px/1.46 -apple-system,BlinkMacSystemFont,Arial,sans-serif;margin:auto;max-width:1500px;padding:3vw;color:#143148;background:#f7f9f9}h1{letter-spacing:-.05em;font-size:clamp(32px,4vw,51px);line-height:1;margin:12px 0 16px}small{color:#087573;font-weight:750;letter-spacing:.11em}p{margin:10px 0;max-width:86ch}button,select,input{font:inherit;color:inherit;accent-color:#087573}button,select{padding:9px 13px;background:white;border:1px solid #abc1c8;border-radius:9px;cursor:pointer}button:hover,button.active{background:#143148;color:white}.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:18px 0}#grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}article{background:white;border-radius:15px;overflow:hidden;border:1px solid #d4e1e4}video{width:100%;display:block;background:#ebf2f5;aspect-ratio:16/9}h2{font-size:19px;margin:14px 17px}article p{padding:2px 16px 6px;font-size:15px}.ok{color:#07645c}.bad{color:#974113}.sub{color:#4a6576;font-size:15px}#shapes{display:flex;flex-wrap:wrap;gap:7px}#shapes button{font-size:14px;padding:7px 12px}#play{background:#00726d;color:white}a{color:#00706b}input{flex:1;min-width:120px}footer{margin-top:20px;border-top:1px solid #c6d6dd;padding-top:9px}#model{font-weight:650}@media(max-width:760px){#grid{grid-template-columns:1fr}body{padding:18px}}
</style></head><body>
<small>DISPENSER STUDY &nbsp; / &nbsp; 22 MATCHED PAIRS</small>
<h1>How does the pill shape change the feed?</h1>
<p>The original gallery kept one triangular tablet fixed to show what changed between mechanisms. Here you can choose the shape. Both designs begin with the same five bodies at the same positions and angles within each pair.</p>
<div class=row><button id=prev aria-label="Previous shape">←</button><select id=choice aria-label="Pill shape"></select><button id=next aria-label="Next shape">→</button><span id=model></span></div>
<div id=grid><article><h2>081 &nbsp; Coast</h2><video id=a muted playsinline controls preload=auto></video><p id=ra></p></article>
<article><h2>116 &nbsp; Extended center roller</h2><video id=b muted playsinline controls preload=auto></video><p id=rb></p></article></div>
<div class=row><button id=play>Play both</button><button id=reset>Restart</button><input id=time type=range min=0 max=1000 value=0 aria-label="Paired film time"><span id=clock></span></div>
<div id=shapes></div>
<footer><p class=sub id=meta></p><p class=sub>These are two complete configurations. The coast setting and the longer roller differ in more than one feature. Each film shows the first request at 0.30× speed, repeat 602, and 125 µs per physics step. A shorter clip holds its last frame. The outcome below each video includes the drive check, which can reject a confirmed exit.</p>
<p class=sub>Each family has one representative model and one starting pile here. These simulations do not estimate reliability. All shapes are approximations. The triangle rerun reproduced film 081, and its comparison matched 116 frame for frame in the recorded simulation data.</p>
<a href="pairs_270101_1203.csv">Download matched results</a> &nbsp; · &nbsp; <a href="commands_270101_1203.json.gz">Raw coast commands</a></footer>
<script>
const rows=DATA,el=id=>document.getElementById(id),vid=[el('a'),el('b')],pick=el('choice'),bar=el('time');
let i=0,playing=false;
const nice=s=>s[0].toUpperCase()+s.slice(1).replaceAll('_',' '),maxT=()=>Math.max(...vid.map(v=>v.duration||0));
function pause(){playing=false;vid.forEach(v=>v.pause());el('play').textContent='Play both'}
function seek(t){vid.forEach(v=>{if(v.readyState)v.currentTime=Math.min(t,v.duration)})}
function choose(n){pause();i=(n+22)%22;pick.selectedIndex=i;let r=rows[i];bar.value=0;
el('model').textContent='Model '+r.case+'   ·   '+r.dimensions_mm+' mm';
el('meta').textContent=r.model+'   ·   '+r.mass+'   ·   Starting pose '+r.pose+'   ·   Right clip '+r.source_clip;
document.querySelectorAll('#shapes button').forEach((b,n)=>b.classList.toggle('active',n===i));
['coast','long'].forEach((k,j)=>{let v=vid[j],pass=r[k+'_accepted'];v.src=r[k+'_path'];v.load();let label=el(j?'rb':'ra');label.className=pass?'ok':'bad';label.textContent=(pass?'Accepted':'Rejected')+'   ·   '+r[k+'_through']+' through   ·   '+r[k+'_confirmed']+' confirmed   ·   '+r[k+'_outcome']})}
rows.forEach((r,j)=>{let b=document.createElement('button');b.textContent=nice(r.shape);pick.add(new Option((j+1)+' / 22    '+b.textContent));b.onclick=()=>choose(j);el('shapes').append(b)});
pick.onchange=()=>choose(pick.selectedIndex);el('prev').onclick=()=>choose(i-1);el('next').onclick=()=>choose(i+1);
el('reset').onclick=()=>{pause();seek(0)};
el('play').onclick=()=>{if(playing)return pause();let t=Math.max(...vid.map(v=>v.currentTime));if(t>=maxT()-.04)t=0;seek(t);playing=true;el('play').textContent='Pause both';vid.forEach(v=>{if(!v.duration||t<v.duration)v.play().catch(pause)})};
bar.oninput=()=>{pause();seek(maxT()*bar.value/1000)};
function update(){let t=Math.max(...vid.map(v=>v.currentTime)),dur=maxT();if(dur)bar.value=Math.round(t/dur*1000);if(playing&&vid.every(v=>v.ended||v.currentTime>=v.duration-.015))pause();el('clock').textContent=(t*.30).toFixed(2)+' s simulated';requestAnimationFrame(update)}
choose(0);update()
</script></body></html>"""
(D/'compare_270101_1203.html').write_text(template.replace('=DATA,','= '+json.dumps(rows,separators=(',',':'))+','))
