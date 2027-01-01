"""Check the split-impact experiment, independently check the archived output counts, and write summary data."""
from evaluate_261230_1117 import *

class Comparison:
    def __init__(self):
        self.r=Results()
        self.raw=read('separate')
        self.split=[]
        self.total=0
        self.exact=0
        self.groups()
        self.effects()
        self.check()

    def groups(self):
        # The middle cell is an exact replay of the selected subset with the corrected contact rule.
        raw=read('confirmation')
        lookup={(t['pill'],t['seed'],float(t['us']),t['turn']):t for t in raw if t['design']==DESIGNS[0]}
        for row in self.raw:
            if float(row['capsule_e'])==float(row['rebound'])==.65:
                self.total+=1
                control=lookup[row['pill'],row['seed'],float(row['us']),row['turn']]
                self.exact+=int(all(row[k]==v for k,v in control.items() if k not in ('case',)))
        self.control=[t for t in raw if t['design']==DESIGNS[0] and float(t['us']) in (25,12.5) and int(t['seed'])<=97504]
        for (u,w,p),data in block(self.raw,'us rebound capsule_e').items():
            starts=[summarize_one('separate',v) for v in block(data,'pill seed').values()]
            direct=select(self.r.fresh,design=DESIGNS[0],us=float(u))
            cohort={(r['seed'],r['pill']):r['signature'] for r in direct if r['seed']<=97504}
            assert len(starts)==48 and cohort=={(x['seed'],x['pill']):x['signature'] for x in starts}
            for x in starts:x['particle_e']=float(p)
            self.split.extend(starts)
        assert len(self.split)==864
        self.grid=summaries(self.split,'us rebound particle_e')
        assert len(self.grid)==18

    def effects(self):
        self.ranges=[]
        for step in (25,12.5):
            d=select(self.split,us=step)
            for axis,vals in [('rebound',['0.4','0.65','0.9']),('particle_e',[.4,.65,.9])]:
                for v in vals:
                    chosen=select(d,**{axis:v})
                    assert len(chosen)==144
                    self.ranges.append(dict(us=step,contact='hardware' if axis=='rebound' else 'capsules',level=v,**describe(chosen)))
        # Average at each common pile before resampling. Four starts per profile is sparse.
        self.block=[]
        for u in (25,12.5):
            for level in ('rebound','particle_e'):
                v=select(self.split,us=u)
                delta=defaultdict(list)
                for t in v:
                    z=float(t[level])
                    if z in (.4,.9):
                        delta[(t['seed'],t['pill'])].append(t['both']*(1 if z==.4 else -1))
                assert {len(a) for a in delta.values()}=={6}
                arr=np.array([sum(a)/3 for a in delta.values()])
                self.block.append(dict(us=u,contact='hardware' if level=='rebound' else 'capsules',piles=len(arr),
                  lower_e_better=int(sum(arr>0)),higher_e_better=int(sum(arr<0)),tied=int(sum(arr==0)),
                  difference_pp=round(100*arr.mean(),2)))
    def check(self):
        self.replay=load('analysis','replay','csv')
        assert len(self.replay)==456
        self.patch=sum(int(r['identical']) for r in self.replay)
        self.changes=sum(r['pairs_before']!=r['pairs_after'] for r in self.replay)
        self.counts=describe([v for v in self.r.seq if v['tag']!='original']+self.split)
        assert self.counts['starts']==3864
        self.combo=summaries(self.r.seq+self.split,'tag')
        assert sum(r['turns'] for r in self.combo)==sum(len(read(t)) for t in list(runs)+['separate'])
        self.input_overlap=max(float(r['initial_mm']) for r in read('confirmation'))
        self.step_counts={k:sum(x['varies'] for x in select(self.r.variation,design=k)) for k in DESIGNS}

    def write(self):
        self.r.write()
        s=datetime.now().strftime('%y%m%d_%H%M')
        for name,tbl in [('separate_contacts',self.grid),('contact_effects',self.ranges),('paired_effects',self.block),
                         ('all_batches',self.combo),('split_sequences',self.split)]:
            write(s,name,tbl)
        values=dict(dem=self.counts,dem_different_packs=len({v['signature'] for v in self.r.seq}),
           any_step_switches=self.step_counts,initial_overlap_fresh=self.input_overlap,patch_replays=len(self.replay),
           patch_exact=self.patch,patch_changes=self.changes,control_identical_turns=self.exact,control_turns=self.total,
           expected_turns=len(self.control))
        with (ROOT/'analysis'/f'audit_{s}.json').open('x') as f:json.dump(values,f,indent=2)
        print(values)
if __name__=='__main__':Comparison().write()
