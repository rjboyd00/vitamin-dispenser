from html.parser import HTMLParser
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import unicodedata,sys
class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines=[]
    def handle_data(self,d):
        d=unicodedata.normalize('NFKC',d.strip())
        if d:self.lines.append(d)
def read(code):
    t=Text()
    try:
        data=urlopen('https://www.kegg.jp/medicus-bin/japic_med_product?id='+code,timeout=16).read()
        t.feed(data.decode('utf8'))
        s=' '.join(t.lines)
        i=s.find('製剤の性状')
        print(code,s[s.find('医療用医薬品'):s.find('医療用医薬品')+30],s[i:i+1000].split('添加物')[0],flush=True)
    except Exception as e:print(str(e),code,flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(read,sys.argv[1:]))
