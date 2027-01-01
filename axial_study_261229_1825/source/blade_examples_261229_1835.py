"""Reproduce two intentionally selected, paired examples from the blade pilot."""
import csv
from pilot_261229_1834 import pilot
from sweep_261229_1833 import batch,ROOT


def read_rows(folder):
    with next(folder.glob('cycles*.csv')).open() as f:
        return {(row['variant'],int(row['seed'])):row for row in csv.DictReader(f)}


def main():
    source=ROOT/'results/pilot_261229_1834'
    pilot_rows=read_rows(source)
    configs={c['name']:c for c in pilot()}
    for seed,device in [(722,'right0'),(701,'right2')]:
        result=batch([configs['fixed'],configs[device]],[seed],1,'blade_example'+str(seed),1,True)
        repeat=read_rows(result)
        if len(repeat)!=2:
            raise ValueError('One matched result per mechanism required.')
        for key,row in repeat.items():
            mismatch=[k for k in row if row[k]!=pilot_rows[key][k]]
            if mismatch:raise ValueError(f'{key} differs in {mismatch}')
            print(key,row['status'],row['drops'],'exits, matched pilot on all',len(row),'fields')


if __name__=='__main__':
    main()
