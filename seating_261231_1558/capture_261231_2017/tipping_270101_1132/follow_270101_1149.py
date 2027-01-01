"""Start shortly before the leading sensor signal, then watch the refill at the next request."""
from film_270101_1147 import *
src=root/'reset_270101_1148'
rows=json.loads(next(src.glob('manifest*.json')).read_text())
def follow(q):
    out=src/q['path']
    with gzip.open(out.with_suffix('.json.gz'),'rt')as f:run=json.load(f)
    v=View(run,az=7,el=25,center=(0,33,5),span=68)
    title={'triangles':'Gate timing','pull_tri':'Pad length and travel','clamp_tri':'Roller hold'}[q['chapter']]
    base=Image.new('RGB',(960,540),bgcolor);d=ImageDraw.Draw(base)
    text(d,30,25,'HOLDING BACK THE NEXT TABLET     /     ARCHIVE CHECKS PASSED',14,teal,True)
    text(d,29,55,title+'   /   '+q['key'].title(),26,ink,True)
    text(d,930,26,'MODEL 9013    /    SEED 120',14,dim,True,'rm')
    text(d,930,53,'125 µs step    •    0.30× speed',16,dim,False,'rm')
    d.rectangle((0,481,960,540),fill=ink)
    text(d,30,511,'First request   •   One confirmed',18,'#b3eada',True)
    ok=q['outcomes'][1]=='strict'
    text(d,930,511,'Second request   •   '+('One confirmed' if ok else 'Optical veto'),18,'#b3eada' if ok else '#ffbe86',True,'rm')
    t=run['frames'][-1][0]
    proc=raw(out)
    try:
        for ms in range(0,t+1,15):
            bg=base.copy()
            composite(bg,v.frame(ms,960,401,1,7),0,74,0)
            pen=ImageDraw.Draw(bg)
            pen.rectangle((0,476,959,480),fill='#ccdadf')
            pen.rectangle((0,476,round(ms*959/t),480),fill='#07aea8')
            mark=round(q['second']*959/t)
            pen.rectangle((mark-2,473,mark+2,480),fill='#ca305a')
            pen.rounded_rectangle((24,88,166,119),9,fill=ink)
            text(pen,95,104,'REQUEST  1' if ms<q['second'] else 'REQUEST  2',14,'#ffffff',True,'mm')
            proc.stdin.write(bg.tobytes())
    finally:
        proc.stdin.close()
        assert proc.wait()==0
if __name__=='__main__':
    with get_context('spawn').Pool(5)as pool:pool.map(follow,rows)
    print(len(rows),'complete')

