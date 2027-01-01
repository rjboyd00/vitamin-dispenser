from wings_270101_1446 import *
# Target only two relocated pinch flags and the 12 mm wing wedge.
if __name__=='__main__':
    keys=[(i,'pile',r,15.625,'reference',271000000)for i,r in ((9013,0),(3661,1),(3347,4),(3347,5))]
    jobs=[(k,c)for k in keys for c in (Long,Trimmed,Wide)]
    with ThreadPoolExecutor(2)as pool:
        rows=list(pool.map(chosen,jobs))
    with open(OUT/'resolve_270101_1450.csv','x') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    assert all(r['solver']==0 for r in rows)
