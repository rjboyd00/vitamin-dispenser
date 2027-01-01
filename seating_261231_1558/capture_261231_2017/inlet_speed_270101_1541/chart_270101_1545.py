"""Draw the fine-step comparison from verified summary tables."""
from pathlib import Path
import csv
from PIL import Image,ImageDraw,ImageFont
d=Path(__file__).resolve().parent
with (d/'results_270101_1543.csv').open()as f:
    panels={(r['surface'],r['program']):r for r in csv.DictReader(f)if r['group']=='all' and r['step_us']=='15.625'}
assert len(panels)==12 and all(r['n']=='135' for r in panels.values())
rows=[('18','18 Hz'),('16.5','16.5 Hz'),('15','15 Hz'),('12','12 Hz'),('12_to_18','12 to 18 Hz'),('0_to_18','Rest to 18 Hz')]
w,h=1470,962
img=Image.new('RGB',(w*2,h*2),'#eff4f5')
art=ImageDraw.Draw(img)
blue='#163446';dim='#476271';green='#00796a';gold='#a54c24';line='#dfebec'
def box(x,y,width,height,c,r=0):
    art.rounded_rectangle((2*x,2*y,2*(x+width),2*(y+height)),radius=2*r,fill=c)
def text(x,y,msg,size=21,color=blue,b=False,anchor='lm'):
    face='/System/Library/Fonts/Supplemental/Arial'+(' Bold'if b else '')+'.ttf'
    art.text((2*x,2*y),str(msg),fill=color,font=ImageFont.truetype(face,size*2),anchor=anchor)
box(0,0,w,10,green)
text(50,52,'DISPENSER   /   LARGE SOFTGEL SIMULATION   /   INLET ONLY',18,green,True)
text(49,112,'Slowing the stairs changes how many reach the ramp',45,blue,True)
text(51,168,'135 matched starts per setting. Each start has one, two, or five identical rigid 25 mm bodies.',23,dim)
for i,(surface,heading,c) in enumerate([('base','Original contacts',gold),('both','Mild compliance on wings and stairs',green)]):
    x=35+710*i
    box(x,212,690,543,'white',15)
    text(x+24,256,heading,29,c,True)
    text(x+24,310,'Stair rate',18,dim,True)
    text(x+199,310,'Reached by 1.35 s',18,dim,True)
    text(x+532,310,'Time (ms)',18,dim,True,'rm')
    text(x+657,310,'Peak (N)',18,dim,True,'rm')
    for j,(key,name) in enumerate(rows):
        t=panels[surface,key]
        n=int(t['approach'])
        y=368+j*61+(13 if j>3 else 0)
        if j==4:box(x+23,y-40,641,2,line)
        text(x+24,y,name,22,blue,j==0)
        box(x+199,y-7,156,14,line,5);box(x+199,y-7,156*n/135,14,c,5)
        text(x+416,y,n,24,c,True,'rm')
        text(x+532,y,round(float(t['time_ms_median'])),22,blue,False,'rm')
        text(x+657,y,format(float(t['peak_N_median']),'.2f'),22,blue,False,'rm')
text(49,797,'Time is median elapsed time, with misses counted at the deadline. Peak is median maximum force in newtons.',21,dim)
text(49,842,'In the last two rows, the speed holds for 120 ms, then rises smoothly over 120 ms. The solver step is 15.625 µs.',21,dim)
box(0,884,w,h-884,blue)
text(50,924,'This test stops at the approach to the ramp. It cannot measure discharge, shell rupture, or a correct dose.',22,'white')
with (d/'comparison_270101_1545.png').open('xb')as f:
    img.resize((w,h),Image.Resampling.LANCZOS).save(f,format='PNG')
