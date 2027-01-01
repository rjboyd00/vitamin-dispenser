"""Rebuild a searchable view of the independent single-body checkout."""
from campaign_261231_1625 import *
from collections import Counter,defaultdict
from html import escape
import csv
URL='http://127.0.0.1:8769'
def report():
    lib=catalog()
    with CHECKOUT.open() as f:raw=list(csv.DictReader(f))
    assert len(raw)==len(lib.cases) and sorted(int(r['case_id'])for r in raw)==list(range(COUNT))
    assert len(set(r['shape_id']for r in raw))==12684
    stats=Counter();groups=defaultdict(Counter);entries=[]
    for r in raw:
        c=int(r['case_id']);case=lib.cases[c]
        assert int(r['seed'])==80000000+c and int(r['shape_id'])==case['id']
        assert int(r['frames'])>0 and int(r['frames'])<=267
        orig=decode(np.frombuffer(bytes.fromhex(r['raw']),dtype=DTYPE)[0])
        assert all(str(val)==r[k] if val!=None else r[k]=='' for k,val in orig.items())
        label=case['label']
        aliases=' '.join(set(sorted([a['code']+' '+a['label'] for a in lib.case_aliases(c)])))
        dims=' × '.join(f"{case[k]:g}" for k in ('length_mm','width_mm','thickness_mm'))
        outcome=r['outcome']
        tags=['started',outcome]
        for k in 'one neck_pass approach any_in_pocket seat pinch_flag overlap_flag'.split():
            if orig[k]:tags.append(k)
        if orig['one'] and not orig['seat']:tags.append('unseated_exit')
        stats.update(tags)
        groups[case['shape']].update(tags)
        entries.append([c,label,case['shape'],dims,round(case['mass_g'],4),int(case['mass_proxy']),
                        outcome,None if orig['solver_code'] else orig['exits'],int(orig['seat']),int(orig['pinch_flag']),aliases,int(case['named'])])
    entries.sort(key=lambda r:(-r[-1],r[0]))
    date=datetime.now().strftime('%y%m%d_%H%M')
    target=HERE/f'single_pill_{date}.html'
    summary=HERE/f'shape_counts_{date}.csv'
    names=sorted(groups,key=lambda k:-groups[k]['started'])
    totals=['started','neck_pass','approach','any_in_pocket','seat','one','unseated_exit','pass','numerical']
    with summary.open('x')as f:
        w=csv.writer(f);w.writerow(['mesh_class',*totals])
        for name,values in [('all',stats)]+[(name,groups[name]) for name in names]:
            w.writerow([name]+[values[k]for k in totals])
    with (HERE/'pilot_261231_1624.csv').open()as f:pilot=list(csv.DictReader(f))
    assert len(pilot)==232 and len(set((r['name'],r['load']) for r in pilot))==232
    def switched(k):return sum(t['250_'+k]!=t['125_'+k] for t in pilot)
    graph=''
    for name in names[:7]:
        g=groups[name]
        graph+=f"""<tr><td><b>{escape(name)}</b></td><td>{g['started']:,}</td>
        <td>{g['approach']:,}</td><td>{g['one']:,}</td><td>{g['pass']:,}</td>
        <td><div class="meter"><span style="width:{100*g['pass']/g['started']:.3f}%"></span></div></td>
        <td>{g['pass']/g['started']:.1%}</td><td>{g['numerical']:,}</td></tr>"""
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Single pill · Dispenser lab</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#143336;background:#f4f3ed;font:16px/1.52 -apple-system,BlinkMacSystemFont,system-ui,sans-serif}main{max-width:1190px;margin:auto;padding:32px 3vw}
nav,.row,form{display:flex;gap:16px;align-items:center;flex-wrap:wrap}nav{justify-content:space-between;margin-bottom:22px}
h1{font:500 clamp(34px,5vw,67px)/1.06 Georgia,serif;letter-spacing:-.034em;max-width:940px;margin:22px 0}
h2{margin:0 0 12px;font-size:23px;letter-spacing:-.035em}p{max-width:91ch;margin:0 0 13px}
a{color:#10625c;text-underline-offset:3px}header{background:#133f40;color:white;border-radius:22px;padding:clamp(24px,4vw,50px)}header p{color:#dbefea}header b{color:#b9e9ce}
section{background:#fff;border-radius:18px;margin:16px 0;padding:24px}small,.meta{font-size:13px;color:#48605e}nav b,header b{font-size:12px;letter-spacing:.12em}
.row{margin-top:25px;gap:10px}.metric{flex:1;min-width:132px;border-top:1px solid #689491;padding-top:11px;color:#ddf4ee;font-size:14px}.metric strong{display:block;font-size:32px;letter-spacing:-.04em;color:white}
figure{margin:0;overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:9px;border-bottom:1px solid #e4ebe7}th{color:#59716d;font-size:12px}td:first-child,th:first-child{text-align:left}
td b{text-transform:capitalize}td a{font-weight:600}tr:hover{background:#f3f8f4}.meter{height:9px;width:100%;min-width:100px;background:#ecf1ea;overflow:hidden;border-radius:6px}.meter span{display:block;height:100%;background:#278474;border-radius:6px}
input,button,select{border:1px solid #c5d8d0;background:white;color:#143336;padding:9px 13px;font:inherit;border-radius:10px}input{flex:1;min-width:140px}button{cursor:pointer;background:#143f40;color:white}button:disabled{opacity:.4}form{gap:8px;margin:16px 0}
.good{color:#00634b}.bad{color:#964725}#grid td:nth-child(-n+4),#grid th:nth-child(-n+4){text-align:left}#grid td:nth-child(2){max-width:255px;white-space:normal}
@media(max-width:650px){section{padding:15px}.row{gap:14px}nav{font-size:14px}}
</style><main>
<nav><b>DISPENSER LAB &nbsp; / &nbsp; 01</b><div><a href="URL/status">Live campaign</a> &nbsp; <a href="URL/">3D player</a> &nbsp; <a href="protocol_261231_1626.md">Protocol</a></div></nav>
<header><b>ONE PILL LEFT &nbsp; / &nbsp; INDEPENDENT CHECKOUT</b>
<h1>Most pills that exited missed the seating check.</h1>"""
    html+=f"""<p>In {stats['unseated_exit']:,} of {stats['one']:,} single exits, the solver did not observe the required flat pose at closure. The shape, orientation, and tightness of the pocket all matter to this test. A failed seating check alone cannot tell us whether a pill would be damaged.</p>
<div class="row">{''.join(f'<div class="metric"><strong>{stats[k]:,}</strong>{v}</div>' for k,v in [('started','Cases tested'),('approach','Reached lip'),('one','One exit'),('pass','Strict passes'),('numerical','Unresolved')])}</div></header>
<section><h2>How different shapes behaved</h2><p>One randomized start per shape and mass case in the fixed wing hopper, eight-tooth alternating stairs, stock pocket, and spring supports. Each row is a count of cases. It cannot estimate repeat reliability for a specific pill.</p>
<figure><table><thead><tr><th>Shape</th><th>Starts</th><th>At lip</th><th>One out</th><th>Passed</th><th colspan="2">Strict pass share</th><th>Unresolved</th></tr></thead><tbody>{graph}</tbody></table></figure>
<small>The seven largest classes are shown. <a href="{summary.name}">All classes</a> · <a href="{CHECKOUT.name}">Raw outcomes</a> · <a href="../library/guide_261231_1618.md">Geometry and mass sources</a></small></section>
<section><h2>Find a pill and watch it move</h2><p>Choose the case number to replay it on this Mac. Try <a href="URL/?case=12511&design=line-wing&load=solo&round=24">a seated capsule</a>, <a href="URL/?case=3661&design=line-wing&load=solo&round=24">the fish-oil model</a>, or <a href="URL/?case=12348&design=line-wing&load=solo&round=24">a stalled drum</a>.</p>
<form onsubmit="return false"><input id="term" type="search" aria-label="Search" placeholder="Name, registry code, or case"><select id="shape" aria-label="Shape"><option value="">All shapes</option>{''.join(f'<option>{escape(k)}</option>' for k in names)}</select><select id="issue" aria-label="Outcome"><option value="">All outcomes</option></select></form>
<figure><table id="grid"><thead><tr><th>Replay</th><th>Label</th><th>Shape</th><th>L × W × T, mm</th><th>Mass, g</th><th>Outcome</th><th>Exits</th><th>Pinch flag</th></tr></thead><tbody id="rows"></tbody></table></figure>
<div class="row"><button id="prev">Previous</button><button id="next">Next</button><span id="position"></span></div>
<p class="meta">An asterisk marks an estimated mass. Dimensions are length, width, and thickness. Replays use the original seed, re-run the model, and verify the recorded metrics. A dash means an outcome was unresolved.</p></section>
<section><h2>What the checks can tell us</h2>
<p>The test started with one object, so double feeding and a follower being held back are impossible to assess here. The repeated study uses four loads across 58 designs. The 12,717 cases represent 12,684 different shapes. Only 75 masses were reported directly. Shape counts reflect this library, with no adjustment for product prevalence.</p>
<p>The model checks a 3° alignment limit and floor and cavity fit at three poses over 20 milliseconds. An oval tablet that falls out sideways can therefore exit without passing. A numerical stop means the assumed drive, contact model, or time step produced an unreliable trajectory. Stopped runs fail this screen. Force flags cannot establish damage.</p>
<p>In a separate stress test, reducing the step from 250 to 125 microseconds changed {switched('success')} strict pass flags, {switched('one')} single-exit flags, {switched('double')} multiple-exit flags, and {switched('outcome')} outcome labels in 232 paired simulations. These cases span all 58 designs, including fixtures without a drum. <a href="pilot_261231_1624.csv">Inspect the pairs</a>.</p></section></main>"""
    html+='<script>const data='+json.dumps(entries,separators=(',',':')).replace('<',r'\u003c')+';'
    html+="""const $=s=>document.getElementById(s),titles={pass:'Strict pass',numerical:'Numerical stop',hopper:'Hopper',bed:'Below track',stairs:'Before lip',transfer:'No fit at closure',pocket:'Missed flat seat',drive:'Motor',pinch:'Force warning',overlap:'Overlap'};
    const options=[...new Set(data.map(a=>a[6]))].sort();for(const k of options)$('issue').add(new Option(titles[k]||k,k));
    let page=0;function draw(){const needle=$('term').value.toLowerCase().trim(),cut=$('shape').value,issue=$('issue').value;
    const list=data.filter(a=>(!needle||String(a[0])===needle||[a[1],a[10]].join(' ').toLowerCase().includes(needle))&&(!cut||a[2]===cut)&&(!issue||a[6]===issue));
    const offset=page*24;$('rows').replaceChildren();for(const a of list.slice(offset,offset+24)){let tr=$('rows').insertRow();const link=document.createElement('a');link.href='URL/?case='+a[0]+'&design=line-wing&load=solo&round=24';link.textContent='▶ '+a[0];tr.insertCell().append(link);
    for(const text of [a[1],a[2],a[3],String(a[4])+(a[5]?' *':''),titles[a[6]]||a[6],a[7]??'—',a[9]?'Yes':a[7]==null?'—':'No'])tr.insertCell().textContent=text;
    tr.cells[5].className=a[6]=='pass'?'good':a[6]=='numerical'?'bad':''}
    $('position').textContent=(list.length?offset+1:0)+'–'+Math.min(offset+24,list.length)+' of '+list.length.toLocaleString('en-US');$('prev').disabled=!page;$('next').disabled=offset+24>=list.length}
    for(const id of ['term','shape','issue'])$(id).oninput=()=>{page=0;draw()};$('prev').onclick=()=>{page--;draw()};$('next').onclick=()=>{page++;draw()};draw();</script></html>"""
    with target.open('x')as f:f.write(html.replace('URL/',URL+'/'))
    print(target,stats)
if __name__=='__main__':report()
