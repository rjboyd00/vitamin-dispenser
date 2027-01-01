"""Index the inlet, gate, refill, and late-intervention examples without a local server."""
from pathlib import Path
import json,html
base=Path(__file__).resolve().parent
def load(folder,name):return json.loads((base/folder/name).read_text())
def chapter(title,desc,folder,items):
    global total
    blocks.append('<section><h2>'+title+'</h2><p>'+desc+'</p><div class="list">')
    for label,link in items:
        p=Path(folder)/link
        assert (base/p).is_file(),p
        total+=1
        blocks.append(f'<a class="row" href="{p}"><b>{total:02d}</b> {html.escape(label)}</a>')
    blocks.append('</div></section>')
blocks=[];total=0
inf='infeed_270101_1148';rs='reset_270101_1148';be='releases_270101_1142';ch='change_270101_1153'
for group,title,desc in [('ledges','Hopper ledges','Five cylinders start in the same place. Watch the throat under the hopper. Compare the tall shelf with the deeper ledge.'),
                         ('actuation','Stair support and gate','Two triangular tablets start together. Watch the second one as the gate tries to isolate the first.')]:
    data=load(inf,group+'_270101_1148.json')
    chapter(title,desc,inf,[(f'All {len(data)} runs',group+'_270101_1148.mp4')]+[(r['variant'].replace('_',' ').capitalize(),r['file'])for r in data])
resets=load(rs,'manifest_270101_1148.json')
for tag,title,desc in [('triangles','Gate timing','See when the blade rises as the next tablet reaches the pocket. Delaying the blade alone did not rescue this second request.'),
                       ('pull_tri','Pad travel','The original pad and the tilted pad have different second requests. Only the first two requests appear in these clips.'),
                       ('clamp_tri','Hold during reset','The roller can press down as the blade opens. Changing the timing or force did not rescue this second request.')]:
    chapter(title,desc+' All six runs use triangle 9013 and repeat 120.',rs,[(r['key'].title(),r['path'])for r in resets if r['chapter']==tag])
chapter('Bevel and clearance','The same leading tablet starts in the pocket. The plain bevel jammed at a 250 µs step, then cleared at 125 µs. The other rows change the geometry.',be,[('Compare all five', 'bevel_270101_1148.mp4'),('Extra opening','peel_open_270101_1148.mp4'),('Extra stop travel','peel_back_270101_1148.mp4')])
chapter('What releases a jam?','Triangle 9013 and repeat 521. Every pose matched for 2.65 s. These clips start at the intervention. Low friction means a simulated coefficient of 0.05. Only reducing friction on both surfaces cleared this run. Removing parts is a diagnostic experiment.',ch,[(r['label'],r['file'])for r in load(ch,'labels_270101_1153.json')])
assert total==47
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Dispenser • Component tests</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 -apple-system,BlinkMacSystemFont,Arial,sans-serif;background:#f7f8f6;color:#153749;margin:0 auto;max-width:1560px;padding:28px 4% 70px}
nav{display:flex;gap:24px;flex-wrap:wrap;border-bottom:1px solid #c7d7db;padding-bottom:16px}a{color:#006760;text-decoration:none;font-weight:600}a:hover{text-decoration:underline}nav b{margin-right:auto;letter-spacing:1.5px;font-size:14px}
h1{font-size:clamp(28px,3.4vw,56px);line-height:1.13;letter-spacing:-.04em;margin:30px 0 10px}h2{letter-spacing:-.03em;margin:0;font-size:24px}p{margin:8px 0 18px;color:#425c67}
main{display:grid;gap:4%;grid-template-columns:60% 36%;margin-top:26px}.player{position:sticky;top:18px;align-self:start}video{width:100%;max-height:62vh;background:#112e40;border-radius:12px;display:block;margin:10px 0 15px}.list{display:flex;flex-wrap:wrap;gap:7px}section{padding-bottom:22px;border-bottom:1px solid #c7d7db;margin-bottom:22px}
.row,button{background:white;display:inline-block;padding:8px 12px;border:1px solid #cedadd;border-radius:8px;color:#183844;font:600 15px/1.4 -apple-system,BlinkMacSystemFont,Arial,sans-serif;cursor:pointer}.row b{font-size:11px;opacity:.75;margin-right:6px}.row[aria-current=true]{background:#016d6a;color:white;border-color:#016d6a}.buttons{display:flex;align-items:center;gap:12px;flex-wrap:wrap}#label{padding:4px 0;font-size:21px}#file{margin-left:auto}
@media(max-width:840px){main{display:block}.player{background:#f7f8f6;top:0;padding-bottom:14px;border-bottom:2px solid #d4e1df;margin-bottom:22px}video{max-height:36vh}nav{gap:12px}.buttons{gap:6px}.row,button{padding:7px 10px}}
</style><nav><b>OPEN VITAMIN DISPENSER</b><a href="tour_270101_1145.mp4">Walkthrough</a><a href="mechanism_gallery_270101_1145.html">Mechanisms</a><a href="releases_270101_1142/pockets_270101_1145.html">Discharge</a><a href="viewer_270101_1141.html">3D viewer</a></nav>
<h1>Where does the next tablet catch?</h1><p>47 films including three combined views. These are selected simulation replays. Compare results within a group, since each group starts at a different point in the feed cycle.</p>
<main><div class="player"><h2 id="label" aria-live="polite"></h2><video controls playsinline preload="metadata" aria-label="Selected simulation"></video><div class="buttons"><button id="prev">Previous</button><button id="next">Next</button><label><input id="advance" type="checkbox"> Play through</label><a id="file">Open MP4</a></div></div>
<div>""" + ''.join(blocks) + """</div></main>
<script>
const all=[...document.querySelectorAll('a.row')],el=s=>document.getElementById(s),v=document.querySelector('video')
let i=-1
function select(j,play=true){
 if(j<0||j>=all.length)return
 if(i>=0)all[i].removeAttribute('aria-current')
 i=j
 const a=all[i]
 a.setAttribute('aria-current','true')
 el('label').textContent=a.closest('section').querySelector('h2').textContent+'   /   '+a.textContent.trim()
 v.src=el('file').href=a.href
 el('prev').disabled=i===0
 el('next').disabled=i===all.length-1
 if(play)v.play().catch(()=>{})
}
all.forEach((a,j)=>a.onclick=e=>{if(e.metaKey||e.ctrlKey)return;e.preventDefault();select(j)})
el('next').onclick=()=>select(i+1)
el('prev').onclick=()=>select(i-1)
v.onended=()=>{if(el('advance').checked)select(i+1)}
select(0,false)
</script></html>"""
with (base/'supplements_270101_1150.html').open('x') as f:f.write(page)
print('Linked',total)

