# Starting piles for the staircase comparison

[Saved poses](rail_fills_261231_0101.json) · [Settling results](packing_checks_261231_0101.csv) · [Initial overlap results](rail_overlaps_261231_0101.csv)

The 144 new piles use 12 capsule profiles and 12 unused seeds, 155401–155412. The saved starting poses contain no dispensing outcomes. Each setup should use the same poses for a given profile and seed. A seed is shared across 12 profiles. The 144 piles therefore do not represent 144 independent random seeds.

| Insert | Length in mm | Diameter in mm | Piles | Retained capsules |
|---|---:|---:|---:|---:|
| H24 | 23.06–23.52 | 8.34–8.56 | 72 | 70 × 16 and 2 × 15 |
| H22 | 21.22–21.80 | 7.44–7.60 | 72 | 72 × 16 |

The original fixture excludes bodies whose top is at least 107.9 mm above its local datum after settling. That left 15 capsules in size00 seed 155401 and BG1 seed 155403. Both piles remain in the set. A separate single-process regeneration reproduced the stored positions and orientations exactly for those two piles, BA1 seed 155401, and BK1 seed 155412.

All pile signatures and center layouts are distinct from the 420 prior starts in the benchmark, fresh, extended, original holdout, and inlet validation files. All 2,302 new centers differ from each other and all 6,716 archived centers after rounding to seven decimal places in mm. The two result tables match the pose file by signature and row order.

The archived G140-L04 packing routine used a 0.25 ms time step and 0.30 friction setting. There were zero MuJoCo warnings. Maximum settling overlap was 0.04346 mm. The lowest capsule tip in the dispenser frame was 87.919 mm. For a single initial force evaluation in the inlet study's contact kernel, full-radius maximum overlap per pile ranged from 0.07590 to 0.14790 mm. The existing startup reduction of 0.15 mm per radius gave zero initial overlap for all 144 piles. The original G140-L04 and the twelve_neat staircase at starting phase gave identical initial overlap results. This checks the inputs at time zero only. It does not test the dispensing cycle, new rail geometries, or physical fit.

## Reproduction

The saved poses can be used directly. Optional regeneration depends on the sibling feeding_261230_1529 and inlet_study_261231_0017 folders. From the Life directory, run the following in a fresh minute because output names are assigned by local time and never overwritten. Supply the newly printed pose file path to the second command to check a regenerated set.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=stairs_261231_0101/input
drum_trials_261229_1637/.venv/bin/python -B "$D/rail_packs_261231_0101.py"
Isetta_261216_1203/.venv/bin/python -B "$D/rail_overlap_check_261231_0101.py" "$D/rail_fills_261231_0101.json"
```

Packing used MuJoCo 4.2.0 and NumPy 2.6.0 with two workers. The initial contact check used NumPy 1.26.4, SciPy 1.17.1, and a C++17 compiler. The SHA-256 digest of the saved JSON is `79410a0e57aa6ca592bcdd9a74ebb242b3e1879eaed844d2d4233c3e2419e0d1`.
