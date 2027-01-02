"""Bench point-to-point wiring. Requires Pillow and Arial."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

class Map:
    ink='#18374b'
    green='#007567'
    blue='#256298'
    ochre='#a34b12'
    gray='#4d6270'
    def __init__(self):
        self.im=Image.new('RGB',(3320,2240),'#edf3f4')
        self.d=ImageDraw.Draw(self.im)
    def text(self,x,y,s,size=22,c=None,bold=False,anchor='lm'):
        font=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',size*2)
        self.d.text((2*x,2*y),s,font=font,fill=c or self.ink,anchor=anchor)
    def box(self,x,y,x1,y1,c='white',r=15):
        self.d.rounded_rectangle((2*x,2*y,2*x1,2*y1),radius=2*r,fill=c)
    def wire(self,x,y,x1,c):
        self.d.line((2*x,2*y,2*x1,2*y),fill=c,width=5)
        for a in (x,x1):
            self.d.ellipse((a*2-7,y*2-7,a*2+7,y*2+7),fill=c)
    def beam(self,x,b,base,rx,tx):
        self.box(x,527,x+780,986)
        self.text(x+29,570,'0'+str(base)+'    Optical channel '+b,29,self.green,True)
        self.text(x+29,614,'Emitter switch    /    2N3904BU',21,self.gray,True)
        for i,(left,right) in enumerate([
          ('3V3  through 180 Ω','TSAL6200 anode (+)'),
          ('TSAL6200 cathode (–)','Transistor collector'),
          (tx+'  through 2.2 kΩ','Transistor base'),
          ('GND  through 100 kΩ','Same base'),
          ('GND','Transistor emitter'),
          ('3V3  through 10 kΩ',rx+' + collector'),
          ('GND','TEFT4300 emitter')]):
            y=654+41*i+(48 if i>=5 else 0)
            c=self.gray if left.startswith('GND') else self.green if left.startswith('3V3') else self.blue
            self.text(x+29,y,left,21)
            self.wire(x+310,y,x+412,c)
            self.text(x+435,y,right,21)
        self.text(x+29,860,'Receiver    /    TEFT4300',21,self.gray,True)
    def draw(self):
        self.text(42,42,'VITAMIN DISPENSER      /      INERT BLANKS ONLY',18,self.green,True)
        self.text(42,98,'Measure the drop before adding motors',43,self.ink,True)
        self.text(1614,93,'PASSIVE BENCH    •    USB POWER ONLY',20,self.ochre,True,'rm')
        self.box(36,151,1624,500)
        self.text(66,194,'01    Pico H',29,self.green,True)
        self.text(623,194,'SparkFun HX711',28,self.green,True)
        self.text(1096,194,'TAL221    /    100 g',28,self.green,True)
        rows=[('40    VBUS','5 V analog','VCC',self.ochre),('36    3V3 OUT','3.3 V logic','VDD',self.green),
              ('08    GND','shared ground','GND',self.gray),('04    GP2','data in','DAT  /  DOUT',self.blue),('05    GP3','clock out','CLK  /  SCK',self.blue)]
        for i,(pin,desc,end,c) in enumerate(rows):
            y=255+i*48
            self.text(66,y,pin,23,self.ink,True)
            self.wire(275,y,600,c)
            self.box(341,y-17,533,y+17,'white',3)
            self.text(436,y,desc,19,c,True,'mm')
            self.text(623,y,end,22)
        self.box(854,235,856,458,'#dae5e8',0)
        for i,(k,v) in enumerate([('RED','Excitation +'),('BLK','Excitation –'),('GRN','Signal +'),('WHT','Signal –')]):
            y=255+i*48
            self.text(905,y,k,21,self.ink,True)
            self.wire(978,y,1070,self.gray)
            self.text(1096,y,v,22)
        self.text(905,448,'Check the bridge leads on the actual cell.',21,self.gray)
        self.beam(36,'A',2,'GP4 (pin 6)','GP6 (pin 9)')
        self.beam(844,'B',3,'GP5 (pin 7)','GP7 (pin 10)')
        self.text(42,1028,'Use separate 5 V and 3.3 V rails. Each beam has its own driver and pull-up. Connect all grounds together.',23,self.ink,True)
        self.text(42,1074,'High enables the emitter. A clear path should read low. Check both channels with each emitter alone, then with both on.',22,self.gray)
        self.im.resize((1660,1120),Image.Resampling.LANCZOS).save(Path(__file__).with_suffix('.png'))
if __name__=='__main__':
    Map().draw()
