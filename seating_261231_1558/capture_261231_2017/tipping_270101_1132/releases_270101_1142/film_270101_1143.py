"""Render chronological orthographic projections of MuJoCo transforms."""
from pathlib import Path
import subprocess, itertools, sys, json
from functools import lru_cache
import numpy as np
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent
STAMP='270101_1143'
W,H=960,630
ink='#183444'
gray='#4f6975'
paper='#eff4f5'
teal='#058471'
gold='#dc8527'
purple='#8556ae'
steel='#607e90'
blue='#3c68bb'
fixed='#b5c6d2'
@lru_cache(None)
def font(n,bold):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',n)
def text(d,x,y,t,n=16,color=ink,b=True):
    d.text((x,y),str(t),font=font(n,b),fill=color,anchor='lm')
def title(idx):
    if idx<=12:
        timing='Late' if idx<7 else 'Early'
        guides=['fixed guides','one moving guide','two moving guides'][(idx-1)%3]
        floor='sliding' if (idx-1)%6<3 else 'hinged'
        return f'{timing} hold   /   {floor} floor   /   {guides}'
    if idx<=17:
        suffix=['sliding floor   /   tapered guides','hinged floor   /   tapered guides','sliding floor   /   guides + stop','split floor   /   fixed guides','split floor   /   attached guides'][idx-13]
        return 'Early hold   /   '+suffix
    return 'Sliding floor   /   '+('0.60' if idx%2==0 else '1.05')+' mm per guide   /   '+('fixed' if idx<20 else 'moving')+' stop'
signs=np.array(list(itertools.product([-1,1],repeat=3)))
class Case:
    def __init__(self,idx,c):
        path=OUT/f'poses{idx:02d}_{c}_270101_1142.npz'
        with np.load(path) as data:
            a={k:data[k] for k in data.files}
        vals=dict(zip(a['fields'],a['values']))
        L,W,H=self.dims=a['dims']
        self.shape=str(a['shape']).replace('synthetic_teardrop','Teardrop*').capitalize()
        self.i=int(a['case'])
        self.r=int(a['rep'])
        self.success=bool(vals['clean'])
        self.exit=1000*vals['exit']
        assert self.success or not self.exit
        self.meta=dict(shape=self.shape,case=self.i,round=self.r,seed=int(a['seed']),archive=str(a['archive']),row=int(a['row']),arm=int(a['arm']),passed=self.success,exit_ms=round(self.exit,2) if self.exit else None,poses=path.name)
        assert a['frames'].shape[0]==601
        self.clouds={}
        for j,n in enumerate(a['labels']):
            vertices=a['pill'] if n in ('lead','follower') else signs*a['size'][j]
            r=a['frames'][:,j]
            self.clouds[n]=vertices.astype('d')@r[:,3:].reshape((-1,3,3)).transpose(0,2,1)+r[:,None,:3]
    def draw(self,img,t,y):
        d=ImageDraw.Draw(img)
        L,w,h=self.dims
        if t>=self.exit and self.success:
            text(d,22,y+39,f'Exit  {self.exit:.2f} ms',15,teal)
        elif t>=600:
            text(d,22,y+39,'No exit by 600 ms',15,'#ac4620')
        else:
            text(d,22,y+39,'Before exit' if t>=300 else 'Loading' if t<240 else 'Gate closing' if t<280 else 'Gate down',15,gray)
        for plan,x in [(True,165),(False,562)]:
            layer=Image.new('RGB',(381,144),'#ffffff')
            pen=ImageDraw.Draw(layer)
            scale=min(370/(3.2*L+10),135/((2*w+3) if plan else (2*h+L+3)))
            center=np.array([191,72 if plan else 5+(2*h+1)*scale])
            if not plan:
                for k in range(2,380,11):
                    v=center[1]+scale*5
                    pen.line((k,v,k+5,v),fill='#bc715e',width=1)
            names=['track','floor','plateL','plateR','guide-1','guide1','side-1','side1','stop','roof','follower','lead','shoe','blade']
            for n in names:
                if n not in self.clouds:continue
                if plan and n in ('roof','shoe'):continue
                if not plan and n.startswith(('guide','side')):continue
                if not plan and n.startswith('plate'):continue
                if plan and n=='blade' and self.clouds[n][t,:,2].min()>h: continue
                p=self.clouds[n][t]
                if plan and n=='lead' and self.exit and t>=self.exit:continue
                pp=p[:,[1,0 if plan else 2]]*[scale,scale if plan else -scale]+center
                if pp[:,1].min()>=144:continue
                hull=pp[ConvexHull(pp).vertices].round().astype(int)
                col={'floor':blue,'plateL':blue,'plateR':blue,'lead':teal,'follower':gold,'shoe':'#bd7329','blade':purple,'stop':steel,'side-1':steel,'side1':steel}.get(n,fixed)
                pen.polygon([tuple(p)for p in hull],fill=col,outline=ink)
            img.paste(layer,(x,y-72))
def film(idx,preview=False):
    cases=[Case(idx,c)for c in (['6659','188','12718'] if idx<18 else ['9013b','188','12718'])]
    base=Image.new('RGB',(W,H),paper)
    d=ImageDraw.Draw(base)
    d.rectangle((0,0,W,75),fill=ink)
    text(d,19,22,f'POCKET RELEASE     /     {idx:02d} OF 21     /     '+('ORIGINAL STARTS' if idx<18 else 'FRESH STARTS'),14,'#9fced2')
    text(d,19,50,title(idx),24,'white')
    text(d,21,98,'Test shape',15,gray)
    text(d,165,98,'PLAN    /    Split floor shown here' if idx in (16,17) else 'PLAN    /    Feed moves right',15,gray)
    text(d,562,98,'SIDE    /    Exit line 5 mm below floor',15,gray)
    for j,case in enumerate(cases):
        y=188+151*j
        d.rounded_rectangle((12,y-72,943,y+71),radius=6,fill='white')
        text(d,22,y-33,case.shape,20)
        text(d,22,y,f'Case {case.i}',15,gray,False)
    for x,n,c in [(20,'First tablet',teal),(149,'Follower',gold),(264,'Gate',purple),(354,'Floor',blue),(440,'Guide or stop',steel)]:
        d.rounded_rectangle((x,578,x+14,592),3,fill=c)
        text(d,x+21,585,n,15,ink)
    text(d,606,585,'23° downhill    /    0.12× speed    /    3D model',15,gray)
    text(d,20,611,'* Synthetic shape. Cutaway views omit obscuring parts. Only the first tablet must fully cross the dashed line.',15,gray,False)
    def frame(t):
        img=base.copy()
        d=ImageDraw.Draw(img)
        text(d,837,34,f'{t:03d} ms',23,'white')
        d.rectangle((0,74,959*t/600,77),fill='#24b3a0')
        for j,case in enumerate(cases):case.draw(img,t,188+151*j)
        return img
    if preview:
        frame(390).save(OUT/f'detail{idx:02d}_{STAMP}.png')
        return
    out=OUT/f'release{idx:02d}_{STAMP}.mp4'
    if not out.exists():
        cmd=['ffmpeg','-nostdin','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','2','-filter_threads','1','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for t in range(0,601,6):
            raw=frame(t).tobytes()
            p.stdin.write(raw)
        for _ in range(19):p.stdin.write(raw)
        p.stdin.close()
        assert p.wait()==0
    print(out.name,flush=True)
    return dict(number=idx,title=title(idx),video=out.name,starts=[q.meta for q in cases])
if __name__=='__main__':
    if len(sys.argv)>1:
        film(int(sys.argv[1]),True)
    else:
        rows=[film(k) for k in range(1,22)]
        (OUT/f'index_{STAMP}.json').write_text(json.dumps(rows,indent=2))
        playlist=OUT/f'playlist_{STAMP}.txt'
        playlist.write_text(''.join("file '"+r['video']+"'\n" for r in rows))
        subprocess.run(['ffmpeg','-loglevel','error','-nostdin','-f','concat','-safe','0','-i',playlist.name,'-c','copy','-movflags','+faststart',f'all_releases_{STAMP}.mp4'],cwd=OUT,check=True)
