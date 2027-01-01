"""Read-only local run browser with deterministic re-simulation and metric comparison."""
from campaign_261231_1625 import *
from player.poses_261231_1617 import movie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from contextlib import closing
from html import escape
import csv,threading,traceback
PORT=8769
ROOT=HERE/'player'/'viewer_261231_1617.html'
lock=threading.BoundedSemaphore(2)
checkout_rows={}
def checkout():
    if len(checkout_rows)!=COUNT:
        with CHECKOUT.open()as f:
            for row in csv.DictReader(f):
                if row.get('opened') and row.get('raw'):
                    checkout_rows[int(row['case_id'])]=bytes.fromhex(row['raw'])
    return checkout_rows

def catalog_data():
    keys='case_id id label shape length_mm width_mm thickness_mm mass_g mass_proxy geometry_proxy'.split()
    return json.dumps(dict(cases=[{k:r[k]for k in keys}for r in catalog().cases],designs=NAMES,
                           loads=LOADS,rounds=ROUNDS,checkout=True),separators=(',',':')).encode()

def replay(c,name,load,rep):
    if not(0<=c<COUNT and name in NAMES and load in LOADS and 0<=rep<=ROUNDS):raise ValueError('Invalid run')
    if rep==ROUNDS:
        if name!='line-wing' or load!='solo':raise ValueError('Checkout is line-wing solo only')
        saved=checkout().get(c)
        rng=80000000+c
    else:
        with closing(read())as db:
            row=single(db,c,NAMES.index(name),load,rep)
        saved=None if row is None else row.tobytes()
        rng=seed(c,load,rep)
    s=setup(c,name,load,rep)
    code,x,d=s.motion(rng,load)
    result=score(s,code,x,d)
    if saved is not None and result.tobytes()!=saved:
        raise RuntimeError('The replay differs from the stored metrics. Do not use it as evidence.')
    summary=decode(result)
    if code:
        summary={k:v for k,v in summary.items() if k in ('outcome','solver_code','max_overlap_mm','opposing_ms','pinch_zone','success')}
    summary.update(seed=rng,elapsed_s=round((len(x)-1)*.01,3),sample_ms=10,
                   max_overlap_at_s=round(d[1],6),peak_speed_mm_s=round(d[6],2))
    return dict(movie=movie(s,x),result=summary,saved=saved is not None)

def stats(case=None):
    with closing(read())as db:
        db.execute('begin')
        _,state,n,started,updated,speed,workers=db.execute('select * from heartbeat').fetchone()
        totals=np.zeros((len(NAMES),len(LOADS),len(EVENTS)+len(CAUSE)),np.int64)
        if case is None:
            for d,m in db.execute('select d,data from totals'):totals[d]=json.loads(m)
        else:
            for b in range(NB):
                for i,blob in db.execute('select id,data from shots where id between ? and ?',(key(case,0,b),key(case,len(NAMES)-1,b))):
                    totals[i%len(NAMES)]+=counts(inflate(blob))
    if case is None:assert int(totals[:,:,len(EVENTS):].sum())==n
    if state in ('running','starting') and time.time()-updated>180:state='check worker, last update over 3 min ago'
    return dict(state=state,complete=n,total=TOTAL,rate=speed,updated=updated,started=started,workers=workers,
                checkout=len(checkout()),n_cases=COUNT,case=case,designs=NAMES,loads=LOADS,events=EVENTS,
                causes=CAUSE,counts=totals.tolist())

def dashboard(case=None):
    a=stats(case);n=a['complete'];rate=a['rate']
    days=(TOTAL-n)/max(rate,.00001)/86400
    eta=f'At this session’s average rate, {days:,.1f} more days of continuous compute.' if rate>0 and n>2500 and n<TOTAL else 'Timing depends on the mix of shapes and the Mac’s availability.'
    when=datetime.fromtimestamp(a['updated']).strftime('%b %d, %H:%M:%S')
    c=12519 if case is None else case
    profile='All cases' if case is None else f"Case {c} · "+escape(catalog().cases[c]['label'])
    table=[]
    for item,values in zip(NAMES,a['counts']):
        for j,m in enumerate(values):
            events=dict(zip(EVENTS,m))
            errors=dict(zip(CAUSE,m[len(EVENTS):]))
            observed=sum(errors.values())
            combined=item.startswith(('line','drum'))
            def cell(k,on=True):
                return str(events[k]) if on and observed else '—'
            link=f'/?case={c}&design={item}&load={LOADS[j]}&round=0'
            resumed=cell('restarted')+' / '+cell('stopped') if events['stopped'] else '—'
            cells=[f'<a href="{link}">{item}</a>',LOADS[j],f'{observed:,}',cell('success'),cell('oriented'),
                   cell('seat',combined),cell('held',combined),cell('one',combined),cell('double',combined),
                   cell('stall',combined),resumed,cell('pinch_flag'),str(errors['numerical']) if observed else '—']
            table.append('<tr class="'+LOADS[j]+'">' + ''.join('<td>'+s+'</td>' for s in cells)+'</tr>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Pill feeder · Live results</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f3f2eb;color:#183332;font:15px/1.52 -apple-system,BlinkMacSystemFont,sans-serif}}
    main{{max-width:1390px;margin:auto;padding:3.4vw}}header,section{{border-radius:17px;padding:24px;margin-bottom:18px;background:white}}
    header{{background:#143d39;color:#fff}}header a{{color:#c7f4d4}}a{{color:#00675d;text-underline-offset:3px}}h1,h2,p{{margin:0 0 12px}}h1{{font-size:clamp(27px,4vw,52px);letter-spacing:-.05em;line-height:1.2}}header b{{color:#b8ebc7}}
    progress{{width:100%;accent-color:#56ba87}}small{{font-size:13px}}input,select,button{{font:inherit;padding:6px 12px;border:1px solid #aac2b9;border-radius:6px;background:white}}button{{background:#143d39;color:white}}
    form{{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:14px}}.wrap{{overflow:auto;max-height:61vh}}table{{border-collapse:collapse;width:100%;font-size:13px;white-space:nowrap;font-variant-numeric:tabular-nums}}
    th,td{{padding:8px 9px;text-align:right;border-bottom:1px solid #dde8e1}}th{{position:sticky;top:0;color:#f2fffa;background:#215651}}td:nth-child(-n+2),th:nth-child(-n+2){{text-align:left}}tr:hover{{background:#eff8f1}}
    </style><main><header><p><b>DISPENSER STUDY &nbsp; / &nbsp; {escape(a['state'].upper())}</b> &nbsp;·&nbsp; {when} local</p>
    <h1>{n:,} of {TOTAL:,} starts saved</h1><progress value="{n}" max="{TOTAL}"></progress>
    <p>{n/TOTAL:.4%} · {rate:.1f} starts per second · {eta}</p>
    <small>Separate single-pill checkout &nbsp; {a['checkout']:,} / {COUNT:,} &nbsp; · &nbsp; <a href="/">Open 3D player</a> &nbsp; · &nbsp; <a href="">Refresh counts</a></small></header>
    <section><h2>{profile}</h2><p>Each design gets 24 starts per case and load. These are raw counts. Early rows cover different cases, so wait for matched comparisons before choosing a design.</p>
    <form action="/status"><label>Case <input type="number" min="0" max="{COUNT-1}" name="case" value="{c}"></label><button>Show case</button><a href="/status">All cases</a>
    <select id="load" aria-label="Filter load"><option value="">All loads</option><option>solo</option><option>last2</option><option>pile</option><option>mixed</option></select>
    <select id="stage" aria-label="Filter module"><option value="">All modules</option><option>hopper</option><option>stairs</option><option>drum</option><option>line</option></select></form>
    <div class="wrap"><table><thead><tr>{''.join('<th>'+s+'</th>' for s in ['Design & replay','Load','Saved','Pass','Oriented','Seated','Held','Single','Multiple','Stall','Resumed / stuck','Pinch flag','Unresolved'])}</tr></thead>
    <tbody>{''.join(table)}</tbody></table></div></section>
    <section><h2>Reading a row</h2><p>Each link opens round 1 for case {c}. The player can also simulate an unsaved run on demand. It will stay outside the saved comparison until its scheduled run.</p>
    <p>Hopper pass requires a whole mesh to clear the slot. Stair pass adds alignment within 12°. Drum and full-line pass require one flat seat, follower clearance through 45°, a completed turn, and that same pill alone exiting. All passes exclude escape, force warnings, and excessive overlap. Held means clear of the swept drum. It can include a follower already past the lip.</p>
    <p>Resumed counts later crossings after low motion, or single exits after an unseated pause at the drum. Unresolved simulations fail the strict screen. Other event counts exclude unobserved outcomes. The pinch flag indicates opposing computed forces, with no inference of actual damage.</p>
    <small>These are rigid-body simulations with uncalibrated inputs. A mixed trial has a skewed target followed by four challenge pills. Five bodies are a short train, not a filled bottle.</small></section></main>
    <script>for(const el of document.querySelectorAll('select'))el.onchange=()=>{{for(const row of document.querySelectorAll('tbody tr'))row.hidden=(load.value&&load.value!==row.className)||!row.cells[0].textContent.startsWith(stage.value)}};</script></html>"""

class Pages(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,kind,payload):
        data=payload if isinstance(payload,bytes)else payload.encode()
        self.send_response(200);self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):
            self.send_error(403);return
        try:
            url=urlsplit(self.path);q={k:v[0]for k,v in parse_qs(url.query,max_num_fields=10).items()}
            if url.path=='/':self.reply('text/html',ROOT.read_bytes())
            elif url.path=='/catalog':self.reply('application/json',DATA)
            elif url.path in ('/status','/stats'):
                c=int(q['case']) if 'case'in q else None
                if c is not None and not 0<=c<COUNT:raise ValueError()
                if url.path=='/stats':self.reply('application/json',json.dumps(stats(c)))
                else:self.reply('text/html',dashboard(c))
            elif url.path=='/movie':
                with lock:
                    ans=replay(int(q['case']),q['design'],q['load'],int(q['round']))
                    self.reply('application/json',json.dumps(ans,separators=(',',':'),allow_nan=False))
            else:self.send_error(404)
        except (ValueError,KeyError):self.send_error(400,'Invalid selection')
        except (BrokenPipeError,ConnectionResetError):return
        except Exception:
            traceback.print_exc()
            self.send_error(500,'Unable to verify replay')
if __name__=='__main__':
    if contract()!=json.loads(META.read_text()):raise RuntimeError('Campaign version mismatch')
    DATA=catalog_data()
    print('Local viewer',PORT,flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Pages).serve_forever()
