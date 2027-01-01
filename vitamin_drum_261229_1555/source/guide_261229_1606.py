"""Create a two-page orientation and assembly guide from the rendered still."""
from pathlib import Path
from datetime import datetime
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
NAVY, GREEN, MUTED, GOLD = '#163342', '#00796E', '#445B67', '#A14F0A'
PALE, SAND, RULE = '#E7F4F0', '#FFF1DC', '#D6E1E3'
FONT, BOLD = 'Helvetica', 'Helvetica-Bold'
mac_fonts = Path('/System/Library/Fonts/Supplemental')
if (mac_fonts/'Arial.ttf').exists():
    FONT, BOLD = 'Regular', 'Strong'
    for font, name in [(FONT,'Arial'), (BOLD,'Arial Bold')]:
        pdfmetrics.registerFont(TTFont(font,str(mac_fonts/(name + '.ttf'))))


class Guide:
    def __init__(self, path):
        if path.exists():
            raise FileExistsError(path)
        self.c = Canvas(str(path), pagesize=(612,792))
        self.c.setTitle('Single-pocket drum  /  Mechanism and build notes')
        self.c.setAuthor('Vitamin dispenser prototype')

    def text(self,x,y,s,size=11,font=FONT,ink=NAVY):
        assert x+pdfmetrics.stringWidth(s,font,size)<595, s
        self.c.setFont(font,size)
        self.c.setFillColor(HexColor(ink))
        self.c.drawString(x,792-y,s)

    def para(self,x,y,s,width,size=10.8,leading=15,ink=MUTED):
        for line in simpleSplit(s,FONT,size,width):
            self.text(x,y,line,size,FONT,ink)
            y+=leading
        return y

    def rect(self,x,y,w,h,ink,r=0):
        self.c.setFillColor(HexColor(ink))
        self.c.roundRect(x,792-y-h,w,h,r,stroke=0,fill=1)

    def header(self,n,title,deck):
        self.text(38,37,'MECHANISM STUDY    /    HAND-DRIVEN PROTOTYPE',9,BOLD,GREEN)
        self.text(501,37,'BUILD   01',9,BOLD,MUTED)
        self.text(37,75,title,28,BOLD)
        self.text(38,98,deck,11,FONT,MUTED)
        self.rect(38,750,536,1,RULE)
        self.text(38,769,'TEST PIECES ONLY     /     Dimensions in millimeters',9,BOLD,MUTED)
        self.text(537,769,f'0{n} / 02',9,BOLD,GREEN)

    def mechanism(self):
        self.header(1,'Single-pocket drum','Open the viewer, select Play, and switch to Rear drive to follow the same turn from behind.')
        self.c.drawImage(str(ROOT/'drum_preview_261229_1600.png'),38,792-115-344.57,536,344.57)
        self.text(39,477,'CUTAWAY   /   DRUM AND DUMMY',9.5,BOLD,GREEN)
        self.text(324,477,'REAR   /   CRANK AND SLIDING YOKE',9.5,BOLD,GOLD)
        self.text(38,512,'One shaft drives both motions',17,BOLD)
        y=self.para(38,533,'The teal drum carries one aligned dummy. A pin 3 mm off the shaft center slides sideways in the orange yoke. Two vertical slots guide the yoke, so its paddle travels up and down 6 mm per turn.',528)
        assert y<=575,y
        for n,(angle,title,desc) in enumerate([
                ('0°','Load','The pocket faces up under the inlet.'),
                ('90°','Carry','The housing covers the loaded pocket.'),
                ('180°','Release','Pause by hand while the dummy drops.'),
                ('300°','Agitate','The paddle peaks before the next load.')]):
            x=38+136*n
            self.rect(x,572,128,78,PALE,7)
            self.text(x+10,595,angle,13,BOLD,GREEN)
            self.text(x+52,595,title,10.5,BOLD)
            bottom=self.para(x+10,614,desc,109,10,13)
            assert bottom<=655,bottom
        self.rect(38,663,536,72,SAND,7)
        self.text(50,683,'The first physical question is whether the next capsule can move.',11.3,BOLD,GOLD)
        end=self.para(50,701,'With two aligned dummies stacked above the drum, the upper one must lift 0.40 mm or shift aside as the rim passes. The animation starts with one seated dummy. Bottle feeding, jams, and counting accuracy remain untested.',507,10.3,13)
        assert end<=744,end
        self.c.showPage()

    def assembly(self):
        self.header(2,'Build the hand-driven prototype','Print one of each of the 11 mechanism parts. The separate dummy measures 23.4 × 8.56 mm.')
        self.rect(38,115,536,74,PALE,7)
        self.text(50,136,'Start with the drum, thumbwheel, and crank.',12,BOLD,GREEN)
        end=self.para(50,154,'Check the D-shaped shaft fit before printing everything. Use 100% scale. The arranged plate spans 210 × 209 mm without a brim. Check the short bridges inside the crank and under the dial mark. The round dummy may need support.',509,10.3,13)
        assert end<=198,end
        self.text(38,218,'Hardware',16,BOLD)
        self.text(150,217,'M3 means a metric screw with a 3 mm nominal diameter.',10,FONT,MUTED)
        rows=[('Frame','6 × M3 × 40 socket screws and 6 hex nuts'),
              ('Base','4 × M3 × 14 low-head screws, heads up to 6.9 wide and 2.6 high'),
              ('Socket','2 × M3 × 12 socket screws'),
              ('Crank','1 × M3 × 6 flat-point set screw'),
              ('Slider','2 × M3 × 16 screws and 2 wide washers (9 outside, 3.2 bore, 0.8 thick)'),
              ('Guide sleeves','2 spacers, each 5 outside, 3.2 bore, and 6 long')]
        for i,(k,v) in enumerate(rows):
            y=242+i*21
            self.rect(38,y+6,536,.7,RULE)
            self.text(38,y,k,10.5,BOLD,GREEN)
            self.text(152,y,v,10.5)
        y=self.para(38,372,'The hardware models omit threads. Check each 2.64 mm pilot and tap for M3 where needed before assembly. Keep the six through-holes clear for the long screws.',533,10.3,13)
        assert y<=406,y
        self.text(38,418,'Assembly order',16,BOLD)
        rows=[
          ('Frame','Sandwich the barrel between the left and right frame halves and the two plates. The rear plate has two posts. Fit the six long screws from the front and snug the nuts evenly.'),
          ('Shaft','Face the dial toward you. With the pocket and dial arrow up, insert the thumbwheel shaft from the front. Slide the crank in from the back and lock its set screw against the flat. Leave the dial and crank free to turn without clamping the plates.'),
          ('Paddle','Pass the paddle through the rear opening. Engage the crank pin in the horizontal slot. Insert the two sleeves through the vertical slots onto the posts. Fasten the washers against the sleeves so the yoke can slide.'),
          ('Stand','Fasten the base from underneath, slide in the tray, and bolt the socket on top. Its smooth 32.8 mm bore illustrates a 32 mm neck. It has no threads or retention. Leave the bottle off during testing.')]
        y=443
        for i,(title,desc) in enumerate(rows,1):
            self.text(38,y,f'{i:02}   {title}',10.8,BOLD,GREEN)
            y=self.para(132,y,desc,441,10.4,13.8)+9
        assert y<=656,y
        self.rect(38,652,536,83,SAND,7)
        self.text(50,674,'First turn  /  use inert dummies only',11.5,BOLD,GOLD)
        end=self.para(50,693,'Turn the empty dial clockwise by hand. Then align one dummy parallel to the shaft, pause at 180°, and check that it clears the outlet. Stop if it binds. Only then try two. Check for a pinch, a missed drop, or an extra drop. Keep this prototype out of daily dosing use.',508,10.4,13.5)
        assert end<=742,end
        self.c.showPage()


if __name__=='__main__':
    dest=ROOT/datetime.now().strftime('build_guide_%y%m%d_%H%M.pdf')
    guide=Guide(dest)
    guide.mechanism()
    guide.assembly()
    guide.c.save()
    print(dest)
