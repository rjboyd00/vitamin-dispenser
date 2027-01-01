"""Retest the one schedule which added completions. Verify that unchanged controller reruns reproduce the locked panel."""
from watch_270101_1202 import *
import counts_270101_1206 as cnt
def second(job):return evaluate(job,[baseline,arms[4]])
def process():
    path=HERE/'repeat_270101_1206.csv.gz'
    sweep(path.name,second,grid(62.5,[611,612,613],allids),7)
    stat=cnt.measure(cnt.readrows(path), HERE.parent/'tipping_270101_1132/repeat_270101_1139.csv.gz')
    with (HERE/'repeat_counts_270101_1206.json').open('x')as f:json.dump(stat,f,indent=1)
if __name__=='__main__':process()
