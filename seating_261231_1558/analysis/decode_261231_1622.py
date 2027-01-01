"""Read-only full video decode. Resume with python3 decode_261231_1622.py --follow.
Uses the standard library, ffmpeg, and ffprobe. No browser, rendering, or solver calls.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fractions import Fraction
import argparse,ast,csv,json,re,struct,subprocess,time,zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
EXPECTED={'history':57,'replay':6,'screen':384,'springs':192,'control':480,'confirm':480,'finer':96}
TABLE=HERE/'decoder_rows_261231_1622.csv'
FIELDS='file group size modified_ns trace_ns codec width height format fps metadata_frames decoded_frames expected_frames duration_s decoded_s result'.split()
MOVIE=re.compile(r'(.+)_\d{6}_\d{4}\.mp4$')


def frames(p):
    # Renderer selects every fourth 5 ms sample, includes the last, then holds 49 frames.
    with zipfile.ZipFile(p) as data,data.open('t.npy') as f:
        magic=f.read(8)
        assert magic[:6]==b'\x93NUMPY'
        fmt='<H' if magic[6]==1 else '<I'
        n=struct.unpack(fmt,f.read(struct.calcsize(fmt)))[0]
        samples=ast.literal_eval(f.read(n).decode('latin1'))['shape'][0]
        return (samples-1+3)//4 + 1 + 49


def call(cmd):
    p=subprocess.run(cmd,text=True,capture_output=True,timeout=180)
    if p.returncode or p.stderr.strip():
        raise RuntimeError(p.stderr.strip()[:350] or f'exit {p.returncode}')
    return p.stdout


def fingerprint(f,tr):
    st=f.stat()
    return (str(st.st_size),str(st.st_mtime_ns),str(tr.stat().st_mtime_ns if tr else 0))


def verify(job):
    f,g,tr,stamp=job
    r=dict(file=str(f.relative_to(ROOT)),group=g,size=stamp[0],modified_ns=stamp[1],trace_ns=stamp[2])
    try:
        cmd=['ffmpeg','-v','error','-nostdin','-xerror','-threads','1','-i',str(f),'-map','0:v:0',
             '-filter_threads','1','-threads','1','-fps_mode','passthrough','-nostats','-progress','pipe:1','-f','null','-']
        decoded=dict(line.split('=',1) for line in call(cmd).splitlines() if '=' in line)
        assert decoded['progress']=='end','FFmpeg did not reach end'
        count=int(decoded['frame'])
        seconds=int(decoded['out_time_us'])/1e6
        r.update(decoded_frames=count,decoded_s=seconds)
        streams=json.loads(call(['ffprobe','-v','error','-threads','1','-select_streams','v:0','-show_entries',
            'stream=codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,duration,nb_frames','-of','json',str(f)]))['streams']
        stream,=streams
        fps=Fraction(stream['avg_frame_rate'])
        duration=float(stream['duration'])
        meta=int(stream['nb_frames'])
        r.update(codec=stream['codec_name'],width=stream['width'],height=stream['height'],format=stream['pix_fmt'],
                 fps=str(fps),metadata_frames=meta,duration_s=duration)
        errors=[]
        if count<=0 or count!=meta:errors.append('decoded frame count')
        if not fps or abs(duration-count/float(fps))>.001:errors.append('stream duration')
        if tr:
            target=frames(tr)
            r['expected_frames']=target
            if count!=target:errors.append('trace mismatch')
            if fps!=50 or Fraction(stream['r_frame_rate'])!=50:errors.append('frame rate')
            if abs(duration-target/50)>.0001 or abs(seconds-target/50)>.0001:errors.append('duration')
            if (r['codec'],r['width'],r['height'],r['format'])!=('h264',768,480,'yuv420p'):errors.append('encoding')
        if stamp!=fingerprint(f,tr):errors.append('changed while reading')
        r['result']=','.join(errors) or 'ok'
    except Exception as e:
        r['result']=f'{type(e).__name__} {e}'.replace('\n',' ')
    return r


def inventory():
    tasks=[]
    for group,limit in EXPECTED.items():
        folder=ROOT/'media'/group
        movies=sorted(folder.rglob('*.mp4')) if group=='history' else sorted(folder.glob('*.mp4'))
        assert len(movies)<=limit,(group,len(movies),limit)
        traces=set()
        for f in movies:
            tr=None
            if group!='history':
                key=MOVIE.fullmatch(f.name)
                assert key,f
                tr=ROOT/'traces'/group/(key[1]+'.npz')
                assert tr not in traces and tr.is_file(),tr
                traces.add(tr)
            if f.stat().st_size>0 and time.time()-f.stat().st_mtime>2:
                tasks.append((f,group,tr,fingerprint(f,tr)))
        if group!='history' and len(traces)==limit:
            assert traces==set((ROOT/'traces'/group).glob('*.npz')),group
    return tasks


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--follow',action='store_true')
    ap.add_argument('--workers',type=int,choices=(1,2),default=2)
    opts=ap.parse_args()
    checked={}
    if TABLE.exists():
        with TABLE.open(newline='') as f:
            for row in csv.DictReader(f):
                if row.get('result')=='ok':checked[row['file']]=row
    with TABLE.open('a',newline='') as out,ThreadPoolExecutor(opts.workers) as pool:
        writer=csv.DictWriter(out,fieldnames=FIELDS)
        if not out.tell():writer.writeheader()
        while True:
            tasks=inventory()
            names={str(job[0].relative_to(ROOT))for job in tasks}
            pending=[]
            for job in tasks:
                old=checked.get(str(job[0].relative_to(ROOT)))
                if not old or tuple(old[k]for k in ('size','modified_ns','trace_ns'))!=job[3]:
                    pending.append(job)
            print('stable files',len(tasks),'pending full decodes',len(pending),flush=True)
            if pending:
                for r in pool.map(verify,pending):
                    writer.writerow(r)
                    out.flush()
                    checked[r['file']]=r
                    if r['result']!='ok':print(r,flush=True)
                    if len(checked)%50==0:print('decoded',len(checked),flush=True)
                continue
            results=[checked[name]for name in names]
            totals=Counter(r['group']for r in results)
            for group in EXPECTED:
                g=[r for r in results if r['group']==group]
                counts=[int(r['decoded_frames'])for r in g if r.get('decoded_frames')]
                print(group,totals[group],'of',EXPECTED[group],'ok',sum(r['result']=='ok'for r in g),
                      'range',min(counts,default=0),max(counts,default=0),'1052',counts.count(1052),flush=True)
            if totals==EXPECTED:
                if any(r['result']!='ok' for r in results):raise SystemExit('Review failed files in '+str(TABLE))
                print('All decodes verified',len(results),flush=True)
                return
            if not opts.follow:raise SystemExit('Incomplete. Resume with --follow.')
            time.sleep(15)


if __name__=='__main__':main()
