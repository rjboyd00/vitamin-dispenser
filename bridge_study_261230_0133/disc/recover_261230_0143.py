from disk_261230_0139 import *
import io
if __name__=='__main__':
    source=ROOT/'run_261230_0140'/'config_261230_0140.json'
    spec=json.loads(source.read_text())
    tag=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/f'run_{tag}'
    folder.mkdir()
    print(folder,flush=True)
    (folder/f'config_{tag}.json').write_text(source.read_text())
    jobs=[([c for c in spec['configs'] if c['pill']==p],s,spec['turns']) for s in spec['seeds'] for p in FRESH]
    start=time.monotonic()
    out=io.StringIO()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j,seq in enumerate(pool.map(run_job,jobs)):
            if j==0:
                writer=csv.DictWriter(out,fieldnames=list(seq[0]))
                writer.writeheader()
            writer.writerows(seq)
            with (folder/f'partial_{tag}.jsonl').open('a') as f:
                print(json.dumps(seq),file=f)
            print(j+1,seq[0]['pill'],seq[0]['seed'],round(time.monotonic()-start,1),len(out.getvalue()),flush=True)
    p=folder/f'cycles_{tag}.csv'
    p.write_text(out.getvalue())
    print('verified bytes',len(p.read_bytes()),len(out.getvalue()),flush=True)
    assert len(p.read_bytes())>=len(out.getvalue())
