"""A dry-fit guide comparison using original CAD and the lower guide alternative."""
from guided_270101_1610 import Guided
from section_270101_1606 import render,navy,teal,dim,Image,ImageDraw,ImageFont,ROOT
def drawing():
    a=Guided();img=Image.new('RGB',(2880,1620),'#EEF3F6');d=ImageDraw.Draw(img)
    def pt(v):return tuple(round(z*2)for z in v)
    def label(x,y,t,h=19,ink=navy,bold=False,anchor='lm'):
        ft=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',h*2)
        coords=pt((x,y));box=d.textbbox(coords,t,font=ft,anchor=anchor)
        assert min(box)>0 and max(box[:1])<img.width and box[2]<img.width and box[3]<img.height
        d.text(coords,t,font=ft,fill=ink,anchor=anchor)
    def line(pts,w=1.4,c=dim):d.line([pt(p)for p in pts],fill=c,width=round(2*w))
    def section(x,z):return 1072+38*x,610-38*(z-10)
    def poly(points,c):d.polygon([pt(section(x,z))for x,z in points],fill=c)
    label(32,43,'A second support below the moving plate',34,navy,True)
    label(32,84,'Longer guides limit skew and catch the plate before its raised edges reach the pocket walls.',21,dim)
    for x in [30,735]:
        d.rounded_rectangle(pt((x,120,x+674,708)),radius=26,fill='white')
    label(51,156,'01    New base and square-bottom plate',23,navy,True)
    label(51,195,'Pocket walls removed to show the two supports.',19,dim)
    parts=[(a.frame(),'7A9CB8'),(a.floor(handle=True).translate((0,11.,0.)),'F08432')]
    img.paste(render(parts,650,365),pt((41,231)))
    label(52,624,'Only the base and plate change.',21,navy,True)
    label(52,664,'Use the same green stop with both fixtures.',18,dim)
    label(757,156,'02    Across the pocket, closed',23,navy,True)
    for s in (-1.,1.):
        poly([(s*x,z)for x,z in [(3.95,10),(7,10),(7,18.70),(3.95,18.70),(3.95,17.90),(4.9,17.9),(4.9,12.95),(3.95,12.95)]],'#708FAC')
        poly([(s*x,z)for x,z in [(3.385,18.70),(4.58,18.70),(4.58,21.28),(3.385,21.28)]],teal)
    poly([(-4.58,12.95),(4.58,12.95),(4.58,17.70),(3.385,17.70),(3.385,18.35),(1.5,17.70),(-1.5,17.7),(-3.385,18.35),(-3.385,17.7),(-4.58,17.7)],'#EF883C')
    label(1072,210,'6.77 mm clear',18,navy,True,'mm')
    label(1072,260,'0.35 at the V tip',17,navy,False,'mm')
    line([(1140,261),(1167,261),section(3.385,18.525)])
    label(1072,362,'0.20 above shoulder',17,navy,True,'mm')
    line([(1161,363),(1200,363),section(4.24,17.8)])
    label(1072,412,'0.32 each side',17,navy,True,'mm')
    line([(1140,412),section(4.74,15.21)])
    label(1072,465,'9.16 mm plate',17,navy,True,'mm')
    label(1072,562,'7.90 mm below',18,navy,True,'mm')
    label(1072,662,'Nominal dimensions in millimetres',18,dim,False,'mm')
    label(34,751,'Geometric check only    •    Less guide play may increase rubbing. Test dry, with the motor disconnected.',20,navy,True)
    label(34,785,'The added ledges were checked as solids. Their friction, wear, and effects on dispensing remain unmeasured.',17,dim)
    return img.resize((1440,810),Image.Resampling.LANCZOS)
if __name__=='__main__':
    image=drawing()
    with (ROOT/'rails_270101_1611.png').open('xb')as f:image.save(f,format='PNG')

