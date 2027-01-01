"""Extend the archived illustrated report with the matched numerical check."""
from report_261230_0211 import *
from resolution_261230_0215 import Resolution

class Extended(Brief):
    def start(self,section,title,sub):
        super().start(section,title,sub)
        self.box(503,756,85,23,white)
        self.text(574,770,f'0{self.page}    /    05',9,'B',teal,True)

    def save(self):
        assert self.page==5
        self.pdf.save()
        print(self.dest)

def p5(b,check):
    b.start('Model audit','The same pile can change outcome',
        'We ran the first two requests again at a third resolution. Only the physics time step changed. The packing, contact parameters, sensor clocks, and actuator commands were held fixed.')
    b.heading(138,'Two ordered deliveries   /   Same 12 starts per design')
    rows=[]
    for label,v in zip(('Original V','V + low lip','G140','G140-L04'),[v for v in check.summary if v['metric']=='ordered']):
        rows.append([label,*[v[t] for t in ('base','half','quarter','changed_2_3','any_change')]])
    b.table(154,[120,74,79,80,96,87],['Geometry','250 µs','125 µs','62.5 µs','Last change','Any change'],rows,(3,),24,10.4)
    b.para(296,'The first three columns count successes at each step in microseconds. Last change counts starts that switched result from 125 to 62.5 microseconds. Any change compares all three. For the first two requests, the clean count and the stricter in-order count agreed on every start in this check.',360,10.45)
    b.callout(366,89,'Do not use these numbers as jam probabilities',
        'G140-L04 stalled on the first command in 0, 4, and 0 starts respectively. Force warnings occurred on 0, 2, and 0 first commands. We cannot tell which individual pile will jam reliably. A larger sample could test whether aggregate rates stabilize.',True)
    b.heading(484,'The smallest useful physical test')
    b.para(510,'1    Film inert capsules on the printed groove. Measure breakaway angle, sliding speed, roll distance, and rebound. Measure vibration at the rail under load. Use these data to adjust the contact model.',553,10.5)
    b.para(566,'2    Load two capsules by hand, then repeat with loose fills. Film the same lip from above and from the side. Track first arrival, angle, full seating, contact with the follower, and every outlet crossing.',610,10.5)
    b.para(623,'3    Keep separate test fills out of calibration. Compare miss and stall counts, crossing times, and failure locations. Inspect the shell after every suspected pinch. Repeat at different fill levels.',668,10.5)
    b.callout(675,63,'Keep the cover fixed for this test',
        'A yielding strip rescued 10 starts but lost 8 that already worked. That small net change on reused piles gives little reason to add a moving part yet.')
if __name__=='__main__':
    q=Resolution()
    for key in ('low','low-L04','G140','G140-L04'): q.compare(key)
    assert all(p[v+'_ordered']==p[v+'_clean'] for p in q.paths for v in ('base','half','quarter'))
    b=Extended()
    for page in (p1,p2,p3,p4):page(b,q.study)
    p5(b,q)
    b.save()
