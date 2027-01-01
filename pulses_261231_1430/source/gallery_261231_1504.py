"""Offline media index. Relative paths keep the unzipped study movable."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
clips=[
('showcase/one_capsule_261231_1451','One capsule at a time','59 s','Start with the short film. Watch one capsule climb the stairs, ride the drum, and drop out. A sideways capsule shows why it is so hard to keep the next one moving.'),
('loaded_video/reversal_261231_1504','What happens if the teeth face the other way?','22 s','Both drums release three capsules. Watch the fourth turn. On the left, capsule 6 lies flat. On the right, capsules 5 and 6 tilt together, and the drum stalls. Both runs use the same 16 starting positions, drive, and hopper.'),
('loaded_video/offset_rails_261231_1445','A jam at the drum','32 s','Watch the gold capsule at 14 seconds. The two eight-tooth rails have either no offset or a 4.26 mm stagger. In this example the shifted version gives eight exits and the aligned one gives five. The adjacent starting pile favored the aligned version.'),
('loaded_video/walking_261231_1439','The hopper runs dry below a full shelf','32 s','Follow capsules 5 and 7. A synchronized mechanism gives one exit. A staggered design with alternating wings, alternating rows, and different orbit timing gives five. Three capsules then stay on the stairs. More than one feature changed here.'),
('video/handoff_261231_1441','Watch the left and right rows trade the load','29 s','The same capsule starts over the same five teeth in both panels. The bars measure each row’s share of upward contact impulse over the last 12 milliseconds. A well-timed handoff can advance the capsule. An alternating load can also leave it sliding backward.'),
('video/pitch_261231_1441','What if the teeth are farther apart?','15 s','A quarter-pitch stagger and an 18 Hz drive are held constant. The same 45.425 mm track carries four, five, six, or eight teeth. The pitch is the distance between consecutive peaks on one row.'),
('video/offset_261231_1441','How far should one row shift?','15 s','With eight teeth, slide the pattern back by zero, a quarter, half, or three-quarters of a pitch. The rails end at the same place, so shifting a pattern also changes the last edge at the ramp.'),
('visual/alternating_261231_1436','How the two halves move','6 s','This motion diagram intentionally leaves the pills out. Left and right move together in one design and in opposite directions in the other. The wing opening stays 12 mm wide. The staircase runs continuously while the upper wings pulse.')]
class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for name,value in attrs:
            if name in ('href','poster','src') and not value.startswith('#'):
                assert (ROOT/value).is_file(),value
def gallery():
    head="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>One capsule at a time · Simulation films</title>
<style>
*{box-sizing:border-box}body{font:17px/1.55 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#112f3e;background:#f0f5f5;margin:0}
main{max-width:1180px;margin:auto;padding:2.2rem 3.5% 5rem}header{border-bottom:1px solid #c5d5d8;margin-bottom:2rem}
h1{font-size:clamp(32px,5.2vw,65px);line-height:1.06;letter-spacing:-.045em;margin:.6rem 0}
h2{font-size:clamp(25px,3vw,35px);line-height:1.14;letter-spacing:-.025em;margin:.6rem 0}p{margin:.6rem 0 1.2rem}
small{display:block;color:#01685f;font-weight:700;letter-spacing:1.7px;font-size:13px;text-transform:uppercase}
figure{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(250px,1fr);gap:2rem;margin:0;padding:2.2rem 0;border-top:1px solid #c5d5d8;align-items:center}
figure:first-of-type{padding-top:0;border:none}video{width:100%;height:auto;border-radius:13px;background:#061523;box-shadow:0 8px 22px #05213512;display:block}
figcaption p{color:#405c69;max-width:52ch}a{color:#00685c;font-weight:600;text-decoration-thickness:1px;text-underline-offset:4px}
footer{background:#0d3041;border-radius:12px;padding:1.8rem 2rem;color:#e9f3f4}footer a{color:#7de5ce}
@media(max-width:800px){main{padding:20px}figure{grid-template-columns:auto;gap:1.2rem}figcaption p{max-width:none}footer{padding:20px}}
</style><main><header><small>Open-source vitamin dispenser &nbsp; / &nbsp; Engineering notebook</small>
<h1>One capsule at a time</h1><p>Eight short films about a bottle, a split staircase, and a drum with a single pocket. All motion is modeled. Physical testing is still ahead.</p></header>"""
    body=''
    for i,(stem,name,time,desc) in enumerate(clips,1):
        body+=f'<figure id="film-{i}"><video controls playsinline preload="none" aria-label="{escape(name)}" poster="{stem}.png" src="{stem}.mp4"></video><figcaption><small>0{i} &nbsp; / &nbsp; {time}</small><h2>{escape(name)}</h2><p>{escape(desc)}</p><a href="{stem}.mp4">Open video</a></figcaption></figure>'
    body+='<footer><h2>Look inside the mechanism</h2><p>These selected examples show how capsules move. Groups of matched starting piles tell us more about how often each design works.</p>'
    links=[('analysis/geometry/tooth_comparison_261231_1450.pdf','Compare the teeth'),('analysis/geometry/hopper_reference_261231_1454.pdf','Compare the hoppers'),('starvation/locations_261231_1436.pdf','See three blockages'),('diagnosis/ledger_261231_1438.csv','Inspect all 28 failures')]
    body+=' &nbsp; · &nbsp; '.join(f'<a href="{path}">{name}</a>' for path,name in links)+'</footer></main>'
    body+='<script>const clips=document.querySelectorAll("video");for (const v of clips) v.addEventListener("play",()=>clips.forEach(other=>{if(other!==v)other.pause()}));</script></html>'
    path=ROOT/f"video_gallery_{datetime.now():%y%m%d_%H%M}.html"
    Check().feed(head+body)
    with path.open('x')as f:f.write(head+body)
    print(path)
if __name__=='__main__':gallery()
