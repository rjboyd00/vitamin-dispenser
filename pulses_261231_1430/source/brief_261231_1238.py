"""Five-page design brief. Matched fills, with a separate sensorless check."""
from draw_261231_1233 import *
from stats_261231_1235 import *
class Brief(Drawing):
    def grid(self,y,width,heads,items,high=(),h=26):
        assert sum(width)==960
        for i,row in enumerate([heads]+items):
            assert len(width)==len(row)
            emph=i-1 in high
            self.box(30,y,960,h,navy if not i else soft if emph else pale if i%2 else white)
            x=30
            for j,(w,value) in enumerate(zip(width,row)):
                self.text(x+(w/2 if j else 10),y+h*.5+4,value,11.5 if i==0 else 12,
                          white if i==0 else teal if emph else navy,j==0 or emph or not i,j!=0,w-9)
                x+=w
            y+=h
    def image(self,path,x,y,w,h):
        self.c.drawImage(str(ROOT/path),x,760-y-h,w,h,preserveAspectRatio=True,mask='auto')
    def note(self,x,y,w,h,title,body,warning=False):
        color=amber if warning else teal
        self.box(x,y,w,h,'#FBF0E5' if warning else soft);self.box(x,y,3,h,color)
        self.text(x+15,y+23,title,14,color,True,limit=w-25)
        self.para(x+15,y+46,body,w-29,int((h-36)//16),12.3,navy)
    def second(self):
        self.c.showPage()
        self.header('What made the difference','The bottle outlet and the reservoir solve different problems. The two 12 mm shelves use different motion amplitudes.',2)
        self.image('model/comparison_261231_1235.png',30,106,625,366)
        self.note(678,106,312,166,'Bottle outlet',
                  'With the inclined stairs alone, the original neck left an isolated group in 11 of 48 layouts. The 30 mm neck left none in this set. Both versions held 15–16 capsules at release. The wider neck also changed the shoulder and seals.')
        self.note(678,284,312,188,'Stair load',
                  'Without a shelf, all 48 wide-neck runs exceeded seven centers on the stairs. The 12 mm centered V reduced the median peak from 14 to 6. It still exceeded seven in 15 fills. A brief pulse could release several capsules at once.',True)
        self.text(30,512,'How the same motor could do both jobs',17,navy,True)
        self.para(30,539,'Use a follower on the stair drive to move both V wings together. The existing rails travel on an inclined path at 18 Hz. Their horizontal and vertical amplitudes are 2.7 and 1.25 mm. The V couples up to 80% of this motion for two cycles, about 111 ms. The side shelf couples up to 45%.',454,6,13)
        self.para(528,539,'The ideal controller reads the number of capsule centers on the stairs. It engages when at most two remain, with at least 280 ms between starts. A drum cam is a mechanical alternative that engages on every return. Neither approach requires a separate shaker in the simulation.',458,6,13)
        self.para(30,654,'The shelf can disturb a pile resting on it. It has no direct contact with a bridge isolated higher in the neck. Both V wings move forward and upward together, so their opening stays constant. These drawings omit the drive linkage and its supports.',940,3,12,navy)
        self.footer('Suggested bench comparison only. The motor load, clutch, sensing, enclosure compliance, print tolerances, and capsule shell strength remain unverified.')
    def third(self):
        self.c.showPage()
        self.header('Ten designs on the same 48 starting piles','All tests used five teeth, a 6 mm rise, 9.085 mm pitch, and the 18 Hz inclined orbit. A stopped run cannot count as successful.',3)
        table={r['design']:r for r in overall(read('held')+read('extras'))}
        fields='allclear peak_on raw passed metered strict7 press stop'.split()
        self.grid(110,[231,94,97,96,91,88,95,87,81],
                  ['Design and gap in mm','Neck clear','Peak¹','8 singles','8 clean','Target','Strict²','Warning','Stall'],
                  [[LABEL[a]]+[f"{table[a][k]:g}" for k in fields] for a in DESIGNS],[7,8],27)
        self.text(30,441,'The staging target combines delivery and inventory',16,navy,True)
        self.para(30,468,'All counts are fills out of 48, except peak. Neck clear means every starting capsule passed entirely below the 88 mm plane at least once by the last attempted closure. The eight singles column requires one detected exit per command. Clean also excludes pending exits and sustained opposing-load warnings. Target means eight clean turns and a peak of seven or fewer.',948,4,12.4)
        self.para(30,541,'¹ Median of the highest sampled stair count in each run. We sampled centers below 44 mm and upstream of the transfer ramp every 2.5 ms. These counts include partial passages. Seven is a screening target from an earlier light-load test. A stall shortens the observation period.',948,3,12.4)
        self.para(30,605,'² Strict requires the staging target, the same capsule seated and released, and numerical overlap no greater than 0.25 mm. The two leading V designs scored 13 and 14 on the main target. The taper improved ten layouts and worsened nine. A paired seed bootstrap gave a difference of +2.1 percentage points with a 95% interval from −18.8 to +25.0. The ranking is unresolved.',945,4,12.4,navy)
        self.footer('All shelf designs use the wider neck. The taper also changes the seals and ledges. Demand rows use an ideal sensor and clutch. One original fill had 15 capsules.')
    def fourth(self):
        self.c.showPage()
        self.header('A fixed shelf can create a second bridge','In this selected run, all 16 capsules had cleared the bottle neck. The stalled pile was now on the shelf.',4)
        self.image('replay/refill_261231_1235.png',30,105,598,379)
        self.note(645,105,345,174,'The same four capsules',
            'The pulse began with two capsules on the stairs. Four more crossed into the stair region by 9.17 s. The fixed arrangement released four capsules over eight turns. The pulsed arrangement released eight. Both used a 13.5 mm V and the same starting poses.')
        self.note(645,294,345,187,'Why full coupling failed',
            'With fixed wings, 47 of 48 runs had an empty turn with capsules still stored above empty stairs. Coupling the full rail stroke continuously pushed the peak above seven in all 48. Both versions recorded zero clean eight-turn fills.',True)
        self.text(30,519,'Can the drum time the pulse without a sensor?',17,navy,True)
        self.para(30,544,'A separate 24-layout check used the same 12 mm V and 30 mm cylindrical neck. The cam peaks at 80% travel within a 32° window around 240° of drum rotation. It engages each return independently of the stair count.',954,3,12.6)
        d={r['design']:r for r in overall(read('passive'))}
        self.grid(583,[254,104,103,101,103,99,100,96],['12 mm V, 24 new fills','Neck clear','Peak','8 singles','8 clean','Target','Warning','Stall'],[[LABEL[a]]+[f"{d[a][k]:g}" for k in ['allclear','peak_on','raw','passed','metered','press','stop']] for a in (STATIC,SHORTCAM,SLIM)],[],27)
        self.footer('The clip uses the first 13.5 mm validation case, BI1 seed 155501. The table uses new 12 mm cases. The passive and active timing laws are idealizations.')
    def fifth(self):
        self.c.showPage()
        self.header('Checks before committing to a design','Each cell below shows clean eight-turn fills followed by fills also meeting the seven-capsule target, out of the same 12 layouts.',5)
        d={(r['design'],r['probe']):r for r in tests()}
        names=[BARE,CAM,SENSE,SLIM,NARROW,SIDE]
        self.grid(110,[306,204,218,232],['Design and opening in mm','Nominal','Finer step','Softer surface'],
            [[LABEL[a]]+[f"{d[a,k]['passed']}   /   {d[a,k]['metered']}" for k in ['base','fine','soft']] for a in names],[3,4],24)
        self.para(30,302,'Nominal and softer runs used 12.5 microsecond steps. Finer runs used 5 microseconds. Treated areas used friction 0.23, rebound coefficient 0.40, stiffness 8,000 N/m, and rolling parameter 0.008. The softer case changed both friction to 0.25 and stiffness to 4,000 N/m. These are modeling inputs. An opposing load of at least 0.5 N for 10 ms triggered a warning. It does not predict damage.',950,5,12.5)
        self.text(30,391,'What the simulations can establish',16,navy,True)
        self.para(30,416,'The runs used rigid capsule shapes with compliant contacts. Lengths ranged from 23.06 to 23.52 mm and diameters from 8.34 to 8.56 mm. A fill contained one size. Six profiles shared eight seed groups in the main set, four other seed groups in the cam check, and two of the original eight in the sensitivity check. Consecutive turns within a fill are dependent.',950,4,12.4)
        self.para(30,483,'An isolated bridge flag requires a group held at or above the outlet for at least 1 s, with centers moving no more than 0.5 mm from their reference positions and no sampled contact with a fully released capsule. It can miss connected arches. Longer bottle columns, humidity, shell seams, deformation, and actual motor reactions were not modeled.',950,4,12.4)
        self.note(30,566,960,121,'Smallest bench experiment',
            'Use inert blanks, a clear guard, interchangeable straight and tapered necks, and a 12 mm V insert. First keep the drum open and compare a fixed shelf with a two-cycle pulse. Film the neck and shelf separately. Count how many cross per pulse and check whether seven is a useful limit. Test guarded indexing only after confirming full seating and checking for interference. Stop on an unseated capsule or visible damage.')
        self.footer('A no-shaker mechanism is plausible. No physical dispenser, capsule safety test, or reliable dosing performance is established by these experiments.')
    def sixth(self):
        self.c.showPage()
        self.header('The taper cleared two bridges. One jam moved.','Follow-up run after inspecting the 24 additional layouts. Only the neck insert changed on the 12 mm demand V.',6)
        self.note(30,111,460,143,'Layout BI1  /  seed 155510',
            'Seven of sixteen capsules had passed below the cylindrical neck at the first closure. With the taper all sixteen passed. The first capsule seated and all eight commands then completed cleanly.')
        self.note(510,111,480,143,'Layout BK1  /  seed 155509',
            'Nine passed under the cylindrical neck. All sixteen passed with the taper, but the drum stalled immediately. At closure the leading tip was 18.3 mm past the lip and angled 35.8° from horizontal. No capsule was seated.',True)
        self.text(30,295,'The two demand V designs on all 72 layouts',17,navy,True)
        self.para(30,320,'The first 48 layouts were part of the primary comparison. The last 24 tapered runs were added after the straight neck showed two isolated bridges. Treat the combined numbers as descriptive. The two layouts above were the only two isolated neck flags among these 72 straight-neck demand runs.',954,3,12.4)
        data={r['design']:r for r in overall([x for tag in ('held','extras','passive','latecone') for x in read(tag) if x['design'] in (SLIM,NARROW)])}
        self.grid(378,[230,115,119,91,100,101,99,105],['12 mm demand V','Neck clear','8 singles','8 clean','Target','Strict','Warning','Stall'],
          [[n]+[data[a][k] for k in 'allclear raw passed metered strict7 press stop'.split()] for a,n in ((SLIM,'Short shoulder, 30 mm'),(NARROW,'Long taper, 30 mm'))],[],30)
        self.text(30,509,'What I would build for a bench test',17,navy,True)
        self.para(30,535,'Keep the two centered wings interchangeable with a single side shelf. Use the same 12 mm opening and a removable neck insert. A long taper requires compatible bottle geometry. It cannot enlarge a smaller bottle opening. Pulse the shelf only on demand and compare with an unpowered shelf before testing automatic indexing.',945,4,13)
        self.note(30,611,960,86,'What the design still lacks',
         'The simulation assumes a perfect count, a lossless motion coupling, and prescribed motion under load. The side shelf did better in some sensitivity checks. No configuration has demonstrated reliable dispensing. Keep the neck and the lower shelf visible in the physical test.')
        self.footer('116 configurations including controls   /   1,956 starts   /   12,252 attempted commands   /   No double exit observed   /   No hardware tests')

if __name__=='__main__':
    path=ROOT/f'reservoir_report_{stamp()}.pdf'
    assert not path.exists()
    b=Brief(path);b.first();b.second();b.third();b.fourth();b.fifth();b.sixth();b.finish();print(path)
