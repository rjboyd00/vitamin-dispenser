"""Visualize one nominal simulation from saved vertex positions and center traces."""
from pathlib import Path
from datetime import datetime
import sys,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import ConvexHull

HERE=Path(__file__).resolve().parent
def extract(p):
    a=np.load(p)
    t=a['time']
    ix=np.abs(t-1.33375).argmin()
    keep=(t>=2.0499)&(t<=2.1001)
    f=p.parent/datetime.now().strftime('stack_focus_%y%m%d_%H%M.npz')
    with f.open('xb') as fp:
        np.savez_compressed(fp,ids=a['ids'],time=t[keep],centers=a['centers'][keep],
            loaded=a['vertices'][ix],load_time=t[ix],load_angle=a['angle'][ix],
            maximum_z=a['vertices'][keep,:,:,2].max(2))
    return f

def draw(f):
    a=np.load(f)
    assert list(a['ids'])==[1,8] and abs(np.rad2deg(a['load_angle']))<.001
    d=json.loads((HERE/'pair_261229_2332.json').read_text())
    c=d['config']
    assert c['tilt']==30 and np.isclose(c['seat'],17.05)
    for i,tag in enumerate(a['ids']):
        r=d['geometry']['times'][str(tag)]
        for col,z,field in [('centers',-29,'center_below_-29'),('maximum_z',-31,'whole_mesh_below_-31')]:
            trace=a[col][:,i]
            if col=='centers':trace=trace[:,2]
            assert np.isclose(a['time'][np.flatnonzero(trace<z)[0]],r[field])
    W,H,S=1540,848,2
    im=Image.new('RGB',(W*S,H*S),'#F2F6F5')
    pen=ImageDraw.Draw(im)
    navy='#113344';slate='#3E5D6D';mute='#587482';bg='#F2F6F5';ink='#1E3E4B';teal='#006D67';amber='#AE450E';white='white';line='#D1DDDF'
    def xy(v):return tuple(round(x*S) for x in v)
    def text(x,y,s,size=24,col=ink,b=False,anchor='lm',limit=None):
        file=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
        font=ImageFont.truetype(str(file) if file.is_file() else ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),size*S)
        if limit:assert font.getlength(s)/S<=limit,s
        pen.text(xy((x,y)),s,font=font,fill=col,anchor=anchor)
    def rect(x,y,r,bot,fill):pen.rectangle(xy((x,y,r,bot)),fill=fill)
    def edge(a,b,fill,width=2):pen.line([xy(a),xy(b)],fill=fill,width=width*S)
    def dotted(x,r,y,color):
        for m in np.arange(x,r,14):edge((m,y),(min(m+7,r),y),color)
    rect(0,0,W,126,navy)
    text(38,40,'Two tablets traveled through one pocket',42,white,True)
    text(39,91,'Simulated 8.1 × 4.1 × 2.6 mm oval tablets   /   Pocket O   /   Direct chute   /   Shaft tilted 30°   /   Fill 3014',24,'#BDDADB')
    rect(26,146,753,699,white);rect(776,146,1514,699,white)
    text(52,187,'1   Stacked at the end of loading',29,navy,True)
    text(52,231,'Side projection in the tilted fixture at 1.33375 s',22,slate)
    x0,y0=362,560
    scale=45
    def x(val):return x0+scale*val
    def z(val):return y0-scale*(val-c['seat'])
    j=c['span']/2
    rect(x(-j)-26,z(22),x(j)+26,y0+25,'#286779')
    rect(x(-j),z(22)-1,x(j),y0,white)
    dotted(x(-j)-27,x(j)+27,z(22.5),slate)
    text(81,287,'Bore radius at centerline during carry',19,mute)
    for i,pill in enumerate(a['ids']):
        pts=a['loaded'][i,:,1:]
        u=pts[ConvexHull(pts).vertices]
        col=teal if pill==1 else amber
        pen.polygon([xy((x(y),z(v))) for y,v in u],fill=col)
        text(x(u[:,0].mean()),z(u[:,1].mean()),'ID '+str(pill),25,white,True,'mm')
    for y in (z(22.5),y0):edge((644,y),(662,y),slate)
    edge((653,z(22.5)),(653,y0),slate)
    text(692,429,'5.45',21,slate,True,'mm');text(692,455,'mm',19,slate,False,'mm')
    # In the fixture frame gravity points 30° from local -Z toward +Y.
    x1,y1=144,387;x2,y2=x1+42,y1+42*np.sqrt(3)
    edge((x1,y1),(x2,y2),navy,4)
    pen.polygon([xy((x2,y2)),xy((x2-16,y2-10)),xy((x2-1,y2-20))],fill=navy)
    text(173,486,'Gravity',19,navy,True,'mm')
    text(355,609,'11.25 mm along the shaft',20,slate,True,'mm')
    text(52,662,'Stack thickness 5.20 mm   /   Floor to bore 5.45 mm',22,ink,True)
    text(802,187,'2   Both centers crossed the outlet',29,navy,True)
    text(802,231,'Local Z position in mm, measured from the shaft',22,slate)
    X=lambda t:880+(t-2.05)*11500
    Y=lambda v:278+(-v-18)*12
    for v in [-20,-25,-29,-35,-40]:
        if v!=-29:edge((880,Y(v)),(1455,Y(v)),line)
        else:dotted(880,1455,Y(v),navy)
        text(865,Y(v),'−'+str(abs(v)),19,navy,v==-29,'rm')
    text(890,Y(-29)-18,'Outlet plane',18,slate,True)
    for i,pill in enumerate(a['ids']):
        col=teal if pill==1 else amber
        t=a['time'];h=a['centers'][:,i,2]
        pen.line([xy((X(b),Y(v))) for b,v in zip(t,h)],fill=col,width=5*S)
        k=np.flatnonzero(h<-29)[0]
        cx=X(t[k]);cy=Y(h[k])
        pen.ellipse(xy((cx-8,cy-8,cx+8,cy+8)),fill=col,outline='white',width=S)
        if pill==1:
            edge((cx+7,cy-8),(cx+37,cy-42),col)
            text(cx+43,cy-52,'ID 1',20,col,True);text(cx+43,cy-26,'2.084 s',20,col,True)
        else:
            edge((cx-7,cy+8),(cx-43,cy+42),col)
            text(cx-49,cy+33,'ID 8',20,col,True,'rm');text(cx-49,cy+59,'2.072 s',20,col,True,'rm')
    edge((880,589),(1455,589),slate)
    for t in [2.05,2.06,2.07,2.08,2.09,2.10]:
        edge((X(t),589),(X(t),595),slate)
        text(X(t),614,f'{t:.2f} s',18,slate,False,'mm')
    text(802,662,'The complete tablet meshes cleared the outlet by 2.095 s.',22,ink,True,limit=690)
    rect(26,719,1514,824,'#DDEEEB')
    text(51,751,'Refining the time step after loading preserved the double exit. Refining it from release produced stalls.',25,teal,True,limit=1445)
    text(51,793,'One selected event from a rigid-body simulation. The frequency of double feeding in hardware is unknown.',23,navy)
    out=HERE/datetime.now().strftime('stacked_pair_%y%m%d_%H%M.png')
    with out.open('xb') as fp:im.resize((W,H),Image.Resampling.LANCZOS).save(fp,format='PNG')
    print(out)
if __name__=='__main__':
    draw(extract(Path(sys.argv[1])) if sys.argv[1:] else HERE/'stack_focus_261229_2333.npz')
