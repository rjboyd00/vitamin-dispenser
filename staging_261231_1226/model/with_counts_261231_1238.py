"""Attach measured outcomes to each earlier kinematic study without mixing denominators."""
from viewer_261231_1228 import HERE,payload
from pathlib import Path
import json
import check_261231_1232 as engine
from stats_261231_1235 import read,overall,stamp
def write():
    scores={r['design']:r for r in overall(read('held')+read('extras'))}
    options=json.loads((HERE/'settings_261231_1233.json').read_text())
    data=payload(engine,options)
    for i,m in enumerate(data['models']):
        if i>=2:
            r=scores[m['id']]
            assert r['starts']==48
            m['result']=f"{r['passed']}/48"
            m['risk']=f"{r['metered']} also stayed at 7 or fewer"
            m['summary']=f"{r['metered']}/48 clean with peak ≤7   ·   {r['press']} with load warnings   ·   {r['stop']} stalls"
            m['note']=m['note'].replace('The original 30 mm cylindrical neck','A 30 mm cylindrical neck')
    page=(HERE/'layout_261231_1228.html').read_text().replace('/*CORE*/',(HERE/'render_261231_1228.js').read_text())
    page=page.replace('/*DATA*/',json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/'))
    page=page.replace('The two earlier designs had different starting loads. No scores are shown for the new reservoir variants.', 'The earlier designs use different starting loads. For the new shelf models and the full-load inclined control, the test used EIGHT commands, 48 matched layouts, and 15–16 capsules at release. The seven-capsule target counts centers in the stair region.')
    page=page.replace('A clean fill completed five commands','A clean fill in the earlier test completed five commands')
    page=page.replace("if(m.result)left.append(' clean fills');","if(m.result)left.append(m.summary?' cleaned all 8 turns':' cleaned all 5 turns');").replace(' cleaned all 8 turns',' · 8 clean turns').replace(' cleaned all 5 turns',' · 5 clean turns')
    page=page.replace("this.find('.note').textContent=m.note;","this.find('.note').textContent=m.note+(m.summary?'  '+m.summary:'');")
    page=page.replace("new Panel('A',0),new Panel('B',1)","new Panel('A',9),new Panel('B',10)")
    page=page.replace('Capsule poses show the start only','Capsule poses show the start only')
    page=page.replace('margin-bottom:12px;gap:7px','margin-bottom:12px;gap:7px')
    out=HERE/f'feeder_models_{stamp()}.html'
    with out.open('x') as file:file.write(page)
    print(out)
if __name__=='__main__':write()
