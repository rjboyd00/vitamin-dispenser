"""Select one shared chute wall profile before using the 64 evaluation shapes."""
from testset_261229_2334 import *
from score_261229_2331 import get,score,clean

def choice():
    data=get('search')
    assert len(data)==512 and all(not r['warnings'] for r in data)
    def rank(chute):
        n,success,stall,timeout,empty,multiple,flag=score([r for r in data if r['design'].split('.')[1]==chute])
        assert n==256
        return success,-multiple,-flag,-stall
    return max(['shelf','direct'],key=rank)

def main():
    chute=choice();jobs=[]
    for k,g in stratified().items():
        for p in g[4:]:
            for stock,seeds in [(16,range(4001,4004)),(30,[4004])]:
                jobs.append(([config(p,k,DRUMS[k],a,chute,stock) for a in [0,15]],seeds,2))
    print('Fixed wall and two trial angles',chute,flush=True)
    run('holdout',jobs,12)
if __name__=='__main__':main()
