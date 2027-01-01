"""Render one recorded first command per entry. Input poses are sampled every five milliseconds."""
from render_270101_1142 import *
from multiprocessing import get_context
from functools import lru_cache
import gzip,subprocess,sys,time
T='270101_1145'
pl=json.loads((root/('playlist_'+T+'.json')).read_text())
@lru_cache(None)
def font(size,bold=False):
    base='/System/Library/Fonts/Supplemental/Arial'
    return ImageFont.truetype(base+(' Bold' if bold else '')+'.ttf',size)
bgcolor='#edf3f4';ink='#122f42';teal='#016d70';dim='#466075'
def text(d,x,y,msg,sz,fill=ink,bold=False,anchor='lm'):
    d.text((x,y),str(msg),font=font(sz,bold),fill=fill,anchor=anchor)
def raw(path,w=960,h=540,fps=20,crf=18):
    return subprocess.Popen(['ffmpeg','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-an','-vcodec','libx264','-threads','1','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
def read(q):
    with gzip.open(root/('takes_'+T)/(Path(q['path']).stem+'.json.gz'),'rt')as f:return json.load(f)
def clip(q):
    out=root/q['path'];out.parent.mkdir(exist_ok=True)
    if out.exists():return
    run=read(q);n=q['num'];size=q['count'];solo=size==1
    title=q['chapter']+'   /   '+q['key'].replace('_',' ').title()
    base=Image.new('RGB',(960,540),bgcolor);d=ImageDraw.Draw(base)
    text(d,30,26,f"{n:03d}    /    DISPENSER LAB     •     SIMULATED CUTAWAY",14,teal,True)
    text(d,29,55,title,26,ink,True)
    text(d,930,26,('UPRIGHT TABLET' if solo else 'FIVE IN FEED')+f"    /    MODEL {q['case']}",14,dim,True,'rm')
    text(d,930,53,f"Seed {q['seed']}    •    {q['us']} µs step    •    0.30× speed",16,dim,False,'rm')
    d.rectangle((0,481,960,540),fill=ink)
    text(d,30,512,'First request',18,'#bcd1da')
    result={'strict':'One confirmed','guide':'Stalled in guide','entrance':'Stopped at entrance','warning':'Warning','optical':'Optical veto','seat':'Seating failure','numerical':'Solver flag'}.get(q['outcome'],q['outcome'])
    text(d,159,512,result,18,'#73e4cc' if q['outcome']=='strict' else '#ffbe86',True)
    text(d,469,512,'Archive checks passed' if q['checked'] else 'Comparative rerun',16,'#c4dce2')
    t=run['frames'][-1][0];trigger=q['trigger']
    v=View(run,az=12,el=38,center=(0,19,12),span=104) if solo else View(run,az=15,el=34,center=(0,-9,19),span=178 if q['case']!=9013 else 161)
    proc=raw(out)
    try:
        for ms in range(0,t+1,15):
            bg=base.copy();im=v.frame(ms,904,401,1,6)
            composite(bg,im,28,74,0)
            pen=ImageDraw.Draw(bg)
            text(pen,930,512,f'{ms/1000:.3f}  s',19,'#ffffff',True,'rm')
            pen.rectangle((0,476,959,480),fill='#c6d7dd')
            pen.rectangle((0,476,round(ms*959/t),480),fill='#05a69c')
            if trigger>0:
                mark=round(trigger*959/t)
                pen.rectangle((mark-2,473,mark+2,480),fill='#ca305a')
            proc.stdin.write(bg.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError(out)
    print('OK',n,flush=True)
if __name__=='__main__':
    requested=[int(i) for i in sys.argv[1:]]
    order=requested or [116,124,126,130,150,135,141]+[i for i in range(1,len(pl)+1) if i not in [116,124,126,130,150,135,141]]
    with get_context('spawn').Pool(6)as pool:list(pool.imap_unordered(clip,[pl[i-1]for i in order]))

