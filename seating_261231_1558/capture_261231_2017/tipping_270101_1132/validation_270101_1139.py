from rollers_270101_1135 import *
def validation(job):return evaluate(job,rollers[:1])
if __name__=='__main__':sweep('repeat_270101_1139.csv.gz',validation,grid(62.5,[611,612,613],allids),5)
