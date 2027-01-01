"""Check step sensitivity on the largest fine-step peak under a compliant soft start."""
import csv
from profiles_270101_1543 import OUT, Profile, pads, partial, original, make_trial, guarded, Long
def replay(us,initial):
    job=(3661, 'pile', 6, us, 1)
    ctor=partial(Profile,profile=original,face=pads[2],initial=initial)
    row=make_trial(job,guarded,{3661:Long},516000000,ctor).trial()
    assert row['pose']=='8999256712774ba9'
    print(us,initial,*(row[f] for f in ['reached','any_peak_N','opp_longest_ms','stair_peak_N','saturated_s']),flush=True)
    return dict(**row,start_hz=initial)
if __name__=='__main__':
    rows=[replay(us,initial)for us in [31.25,15.625,7.8125,3.90625]for initial in [0.,18.]]
    with (OUT/'outlier_270101_1551.csv').open('x',newline='')as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
