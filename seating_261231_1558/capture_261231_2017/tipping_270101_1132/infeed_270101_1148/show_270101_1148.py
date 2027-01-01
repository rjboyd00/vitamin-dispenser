"""Render the recorded world-space vertices as two orthographic projections."""
import gzip,json,subprocess,functools,sys
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
mint='#71e6c4';paper='#f7f8fa';sub='#b1c3d4';night='#081923';panel='#102938'
@functools.lru_cache(None)
def font(n):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',n)
def hull(points):
    a=sorted(set(points))
    def side(rows):
        s=[]
        for x,y in rows:
            while len(s)>1:
                l,b=s[-2];r,t=s[-1]
                if (r-l)*(y-b)>(x-l)*(t-b):break
                s.pop()
            s.append((x,y))
        return s[:-1]
    return side(a)+side(a[::-1])
def enrich(meta):
    ledges=meta['chapter']=='ledges'
    meta['settings']=dict(zip(['raised_side_sign','edge_mm'] if ledges else ['roller','floating_shoe','fixed_spine','closed_end','gap_mm'],meta['parameters']))
    meta['repeat']=96 if ledges else 10
    meta['archive']='shelves_261231_2231.csv.gz' if ledges else 'registry_261231_2109.sqlite'
    meta['sample_ms']=10
    meta['protocol']='rest' if ledges else 'nominal'
    meta['evidence']='Matched rerun of one selected start. Qualification is specific to this historical test.'
    return meta
def movie(src):
    meta,seq=json.load(gzip.open(src,'rt'));i=meta['index'];ledge=meta['chapter']=='ledges'
    im=Image.new('RGB',(1152,648),night);p=ImageDraw.Draw(im)
    def label(x,y,text,color=paper,n=18):p.text((x,y),text,font=font(n),fill=color)
    title='HOPPER LEDGES' if ledge else 'STAIR SUPPORT & GATE'
    label(28,19,f'{title}    /    {i:02} of '+('06' if ledge else '10')+'     •     MATCHED RERUN     /     125 µs',mint,17)
    meta['through']=int(meta['through'])
    a=meta['parameters'];name=meta['variant']
    if ledge:name=name.title()+('   /   Original V wings' if i==1 else f'   /   Raised lip at x = {a[0]*a[1]:+.1f} mm')
    else:name+=f'   /   {a[4]:.1f} mm gap'
    label(26,50,name,paper,29)
    for left,right,tag in ((22,314,'HOPPER    /    FRONT' if ledge else 'INFEED    /    FRONT'),(326,1130,'FEED TO OUTLET    /    SIDE')):
        p.rounded_rectangle((left,105,right,525),12,fill=panel);label(left+16,119,tag,sub,15)
    label(30,548,('5 cylinders    /    12564    /    repeat 96' if ledge else '2 triangles    /    10344    /    repeat 10'),paper,19)
    status=meta['force_ok'if ledge else 'qualified']
    label(500,548,f"Run result    /    {meta['through']} through    /    "+('checks passed' if status else 'check failed  •  '+meta['outcome']),mint if status else '#ffb083',19)
    label(30,590,'Simulated motion at ¼ speed. Colored pieces keep their identities. Views overlap and omit walls for clarity.',sub,17)
    label(30,616,'One selected start per design. Overlapping projections alone do not establish contact.',sub,16)
    for x in [168-16.2*3.01,168+16.2*3.01]:p.line((x,154,x,384),sub,2)
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1152x648','-r','25','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/meta['file'])],stdin=subprocess.PIPE)
    for j,(ms,z) in enumerate(seq):
        image=im.copy();p=ImageDraw.Draw(image)
        label(955,24,'%5.3f s'%(ms/1000),paper,23)
        p.rectangle((23,530,23+1105*ms/seq[-1][0],533),fill=mint)
        if not ledge and ms>=360:
            p.rectangle((22,105,314,525),fill=panel)
            label(38,119,'STAIRS    /    END VIEW',sub,15)
        for k,v in z.items():
            color,edge='#3f6079','#99b5ca'
            if k in ('43','44'):color,edge='#296758',mint
            elif k in ('41','42'):color,edge='#85575f','#ef9e97'
            elif k.isdigit() and 45<=int(k)<=52:color,edge='#204c6a','#70b9ef'
            elif k.isdigit() and 54<=int(k)<=62:color,edge=None,mint
            elif k=='roller':color,edge='#be496a','#ffadc0'
            elif k=='shoe':color,edge='#7b6a9d','#d2bcff'
            elif k.startswith('pill'):color,edge=['#fac850','#e87d53','#a98ceb','#79ccea','#e1e9a2'][int(k[-1])],paper
            if k.startswith('pill')and (min(x[1]for x in v)<-90 or min(x[0]for x in v)>25 or max(x[0]for x in v)<-25):continue
            for ax in [0,1]:
                if ax==0:
                    if not ledge and ms>=360 and k in ['43','44']:continue
                    if k.startswith('pill'):
                        if not ledge and ms>=360 and max(c for _,_,c in v)>47:continue
                        if min(b for _,b,_ in v)>(-39.8 if ledge else -21.6):continue
                    elif k not in ['43','44','45','54','41']:continue
                    left,base,mag=(168,518,3.0) if ledge or ms<360 else (168,500,7.5)
                else:
                    if k in ('43','44'):continue
                    if k.startswith('pill')and (max(c for _,_,c in v)>50 or min(c for _,_,c in v)<-23):continue
                    left,base,mag=740,403,5.14
                poly=hull((round(left+u[ax]*mag),round(base-u[2]*mag))for u in v)
                if len(poly)>=3:p.polygon(poly,fill=color,outline=edge,width=2)
        if j==0 or j==len(seq)-1:
            label(953,60,'START' if j==0 else 'END',mint,18)
        enc.stdin.write(image.tobytes()*(11 if not j else 24 if j==len(seq)-1 else 1))
    enc.stdin.close();assert enc.wait()==0
    print(meta['file'],flush=True)
    return enrich(meta)
if __name__=='__main__':
    for chapter,num in [('ledges',6),('actuation',10)]:
        paths=sorted(D.glob(chapter+'_??_270101_1148.json.gz'));assert len(paths)==num
        with ThreadPoolExecutor(3) as pool:rows=list(pool.map(movie,paths))
        (D/(chapter+'_270101_1148.json')).write_text(json.dumps(rows,indent=1))
        subprocess.run(['ffmpeg','-v','error','-y','-protocol_whitelist','file,pipe','-f','concat','-safe','0','-i','pipe:0','-c','copy','-movflags','+faststart',str(D/(chapter+'_270101_1148.mp4'))],input=''.join("file '"+(D/r['file']).as_uri()+"'\n"for r in rows),text=True,check=True)
