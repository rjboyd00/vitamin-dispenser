"""Extract registry-reported pill geometry from the frozen 19 March 2023 snapshot."""
import csv
import hashlib
import io
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
URL = ('https://raw.githubusercontent.com/SWproject-syu/capstone-2023-medication-grain-identification-data/'
       'ad5d87d2fdeccda23d25c66a86ba9d5c4be053b4/docs/OpenData_PotOpenTabletIdntfc20230319.xls')
SHA = 'd3c8d4dbc625b879622f6a3bbd07fbbcc4b974f3bc7807a7248b037c4d263418'
SHAPE = dict(zip('원형 장방형 타원형 기타 사각형 팔각형 삼각형 마름모형 오각형 육각형 반원형'.split(),
                 'round oblong oval other quadrilateral octagon triangle diamond pentagon hexagon semicircle'.split()))

def form(s):
    if s.startswith(('질','흡입','정량','부착')): return 'other'
    if '경질캡슐' in s: return 'hard_capsule'
    if '연질캡슐' in s: return 'softgel'
    if '캡슐' in s or s=='스팬슐': return 'capsule'
    if '정' in s: return 'tablet'
    return 'other'

def records():
    path=ROOT/'mfds_261229_2331.xls'
    raw=path.read_bytes() if path.exists() else urllib.request.urlopen(URL,timeout=90).read()
    assert hashlib.sha256(raw).hexdigest()==SHA
    with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open('xl/worksheets/sheet1.xml') as stream:
        for _,row in ET.iterparse(stream,events=('end',)):
            if not row.tag.endswith('}row'): continue
            src={c.attrib['r'].rstrip('0123456789'):''.join(c.itertext()).strip() for c in row}
            number=int(row.attrib['r'])
            row.clear()
            if number==1:
                assert [src[i] for i in 'AINOPV']==['품목일련번호','의약품제형','크기장축','크기단축','크기두께','제형코드명']
            else:
                yield number,src

def extract():
    for number,src in records():
        shape=SHAPE[src['I']]
        category=form(src.get('V',''))
        dims=[float(src[k]) if re.fullmatch(r'\d+(?:\.\d+)?',src.get(k,'')) else None for k in 'NOP']
        l,w,t=dims
        flag='ok'
        if category=='other': flag='other_form'
        elif None in dims: flag='incomplete'
        elif not (3<=l<=32 and 2<=w<=22 and 1<=t<=15): flag='outside_bounds'
        elif l<w or t>l: flag='axis_order'
        elif shape=='round' and l/w>1.05: flag='round_mismatch'
        yield dict(row=number,id=src['A'],shape=shape,form=category,length=l,width=w,thickness=t,flag=flag)

if __name__=='__main__':
    data=list(extract())
    assert len(data)==25041 and len({r['id'] for r in data})==25026
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=ROOT/f'pills_{stamp}.csv'
    with out.open('x',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    good=[r for r in data if r['flag']=='ok']
    print(out.name,Counter(r['flag'] for r in data))
    print(len(good),len({r['id'] for r in good}),len({tuple(r[k] for k in ['shape','form','length','width','thickness']) for r in good}))
    print(Counter(r['shape'] for r in good), Counter(r['form'] for r in good))
