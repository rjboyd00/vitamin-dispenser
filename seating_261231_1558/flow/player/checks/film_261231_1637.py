from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
import numpy as np,json,subprocess,cv2
ROOT=Path(__file__).parent
r=json.loads((ROOT/'cycle_261231_1635.json').read_text())
times=np.array(r['times']);assert sum(times>0)==4
names=['Amber','Mint','Coral','White','Violet']
colors=['#FFBA33','#6CF2CD','#FF8B79','#F8F5F1','#C4A4FF']
data=[np.memmap(ROOT/f'cycle{j}_261231_1636.bin',mode='r',dtype='uint8',shape=(267,500,w,4))for j,w in enumerate((730,510))]
white='#f0f7fc';sea='#67e4c1';ink='#102d3e';sub='#47677c'
@lru_cache
def font(n,bold):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf',n)
def draw(k):
 t=k/100
 img=Image.new('RGB',(1280,800),'#f4f8fa')
 d=ImageDraw.Draw(img)
 def text(x,y,s,n,col=white,bold=True,anchor='lm'):
  ft=font(n,bold); bb=d.textbbox((x,y),s,font=ft,anchor=anchor);assert bb[0]>=0 and bb[2]<1280,(s,bb)
  d.text((x,y),s,font=ft,fill=col,anchor=anchor)
 d.rectangle((0,0,1280,92),fill=ink)
 text(22,28,'One commanded cycle, four exits',34)
 text(23,69,'3D SIMULATION    /    CASE 2074    /    Adderall 10 mg IR model    /    5 tablets    /    Seed 32199152',18,sea)
 text(1254,29,f'{t:.2f} s',29,white,True,'rm')
 text(1254,69,'4× slower  ·  holds at key frames',16,sea,True,'rm')
 text(22,116,'Fixed wings and alternating stairs',21,ink)
 text(757,116,'Drum end view   /   housing removed',21,ink)
 for q,x,w in [(0,14,730),(1,756,510)]:
  p=Image.fromarray(np.asarray(data[q][k]),'RGBA')
  d.rectangle((x,140,x+w-1,639),fill='#19364a')
  img.paste(p,(x,140),p)
 for x in range(766,1255,16):d.line((x,579,x+9,579),fill='#94bcc7',width=1)
 text(769,595,'Exit plane',15,'#c4e6f4')
 count=int(((times>0)&(times<=t)).sum())
 text(1238,166,f'{count} exits' if count!=1 else '1 exit',22,sea,True,'rm')
 text(34,166,'3D cutaway',18,'#bcdce7')
 d.rectangle((14,646,1266,651),fill='#ccdfe5')
 d.rectangle((14,646,14+1252*k/266,651),fill='#008471')
 if k<70:msg='Five tablets enter the dispenser. Each color follows one tablet through the run.'
 elif k<117:msg='The tablets reach the drum. Watch how many fit inside a single pocket.'
 elif k<=160:msg='At 1.60 seconds, four tablets crowd into the pocket. The model fails the single-tablet seating check.'
 elif k<220:msg='The drum turns toward the outlet with four tablets inside. The white tablet stays above it.'
 elif k<236:msg='Watch the exit plane on the right. The model counts each tablet as its center crosses the line.'
 else:msg='Four tablets crossed the exit plane in about 23 milliseconds. This run failed the one-at-a-time check.'
 text(22,681,msg,22,ink)
 for i in range(5):
  x=26+i*178
  d.ellipse((x,712,x+19,731),fill=colors[i],outline=ink,width=1)
  text(x+29,722,names[i]+(' · out' if 0<times[i]<=t else ''),19,ink)
 text(1254,723,'Line-wing  /  pile  /  round 1',18,sub,True,'rm')
 text(22,767,'Selected model run with a stock drum and spring supports. Colors identify simulated bodies. Physical testing is still needed.',17,sub,False)
 return img
path=ROOT.parent/'four_exits_261231_1637.mp4'
with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-s','1280x800','-pix_fmt','rgb24','-r','25','-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)as out:
 for k in range(267):
  img=draw(k);buf=img.tobytes()
  if k in (90,160,220,234,266):img.save(ROOT/f'cycle{k}_261231_1637.png')
  for _ in range({160:35,232:12,234:12,235:12,266:65}.get(k,1)):out.stdin.write(buf)
 out.stdin.close();assert out.wait()==0
print(path)
