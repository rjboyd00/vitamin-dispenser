"""Compare resolutions and cover variants using the same starting poses."""
from datetime import datetime
from score_261230_0208 import Study, PHASES, ROOT, collect, ok, clean, streak, dump, paired

class Resolution:
    def __init__(self):
        self.study = Study(PHASES + ['refine'])
        self.paths = []
        self.summary = []
        self.lifts = []

    def compare(self, k):
        tables = [collect(self.study.group(b, k+suffix), 'pill seed')
                  for b, suffix in (('verify',''), ('sensitivity','.fine'), ('refine','.quarter'))]
        keys = sorted(tables[1])
        assert keys == sorted(tables[2]) and len(keys) == 12
        for key in keys:
            cells = [t[key][:2] for t in tables]
            assert len({cell[0]['start_signature'] for cell in cells}) == 1
            assert [cell[0]['turn_step'] for cell in cells] == [.00025, .000125, .0000625]
            row = dict(design=k,profile=key[0],seed=key[1])
            for label, cell in zip(('base','half','quarter'),cells):
                row[label+'_ordered'] = int(streak(cell, 2))
                row[label+'_clean'] = int(streak(cell, 2, clean))
                row[label+'_first_stall'] = int(cell[0]['status'] == 'stall')
                row[label+'_first_flag'] = int(cell[0]['pinch_ms'] >= 10)
            self.paths.append(row)
        subset = self.paths[-12:]
        for metric in ('ordered','clean','first_stall','first_flag'):
            a, b, c = [[r[v+'_'+metric] for r in subset] for v in ('base','half','quarter')]
            self.summary.append(dict(design=k,metric=metric,packs=12,base=sum(a),half=sum(b),quarter=sum(c),
                    changed_1_2=sum(i!=j for i,j in zip(a,b)),changed_2_3=sum(i!=j for i,j in zip(b,c)),
                    any_change=sum(not i==j==z for i,j,z in zip(a,b,c))))

    def run(self):
        for k in ('low','low-L04','G140','G140-L04'):
            self.compare(k)
        control = self.study.group('verify','G140-L04')
        for k in ('float0.0','float2.5'):
            self.lifts.append(dict(control='fixed',alternative=k,**paired(control,self.study.group('relief',k))))
        stamp = datetime.now().strftime('%y%m%d_%H%M')
        for name, data in [('matched',self.paths),('refinement',self.summary),('cover',self.lifts),('all_batches',self.study.jobs)]:
            dump(ROOT/'analysis'/f'{name}_{stamp}.csv',data)
        print(self.study.stats)
        print(self.study.jobs[-1])
        for r in self.summary:
            if r['metric']=='ordered': print(r)

if __name__ == '__main__':
    Resolution().run()
