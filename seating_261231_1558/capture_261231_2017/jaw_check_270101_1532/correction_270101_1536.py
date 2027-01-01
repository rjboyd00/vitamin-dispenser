from probe_270101_1535 import *
class Ideal(Motion):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        a=self.errors[:1604].reshape(-1,4)
        a[:,[0,1,3]]=0.
class Hall(Motion):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        a=self.errors[:1604].reshape(-1,4)
        a[:,:2]+=self.cal
class Drift(Motion):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        a=self.errors[:1604].reshape(-1,4)
        a[:,:2]+=self.cal-self.bias
class Refined(Motion):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        a=self.errors[:1604].reshape(-1,4)
        a[:,:2]+=(self.cal-self.bias)
        a[:,:2]*=.5
def run(job):
    q,c=job
    t,r=reproduce((*key(q),float(q['us']),1),implementation=c)
    baseline=refset[q['seed']]
    assert baseline['pose']==r['pose']
    fields='seed case pose gap_turn pinch_flag overlap_flag unsafe_command beam_turn attempt turn lower counted_one success'.split()
    return dict(mode=c.__name__,h=q['h'],changed_at=q['check'],**{k:r[k]for k in fields},**{'stock_'+k:baseline[k]for k in fields[3:]})
if __name__=='__main__':
    q=[r for r in trace if r['reason']=='jaw'and float(r['sample_gap'])<3.5]
    assert len(q)==6
    with ThreadPoolExecutor(2)as pool:
        rows=list(pool.map(run,[(a,b)for a in q for b in (Ideal,Hall,Drift,Refined)]))
    with open(HERE/'correction_270101_1536.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
