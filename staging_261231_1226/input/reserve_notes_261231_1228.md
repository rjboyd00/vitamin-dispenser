# Fresh H24 starting layouts

[Saved poses](reserve_261231_1226.json) · [Fixture checks](reserve_checks_261231_1226.csv) · [Solver startup overlap checks](reserve_overlaps_261231_1228.csv)

This set holds 72 new bottle layouts across 12 seed groups and six capsule models. Seeds 155501 through 155512 are shared by the models, in the same order each time. Use the layout signature to pair each setup with its comparison. For uncertainty estimates, keep the six layouts from a seed together. No feeding results entered generation or selection.

| Profile | Length (mm) | Diameter (mm) | Mass (g) |
|---|---:|---:|---:|
| BI1 | 23.06 | 8.34 | 0.75014 |
| BJ1 | 23.31 | 8.35 | 0.71970 |
| size00 | 23.40 | 8.56 | 0.80000 |
| BG1 | 23.13 | 8.40 | 0.83255 |
| BK1 | 23.39 | 8.34 | 0.74852 |
| BE1 | 23.52 | 8.34 | 0.73530 |

The inherited fixture retained 15 capsules for BE1 seed 155508 and BJ1 seed 155511. Each other layout retained 16. All 1,150 capsule centers are distinct at seven decimal places in mm. None match the 9,018 centers in the 564 earlier bottle layouts from the six archived input sets. Seeds and signatures are disjoint from those prior layouts. Each signature covers the local pose array before the dispenser offset. World coordinates and signatures were independently checked against those arrays.

## Initial contact checks

The packing model used the same 0.25 ms step and 0.30 friction as the earlier study. No MuJoCo warnings occurred. The largest fixture penetration was 0.02812 mm. At full radius, the lowest capsule tip was at 87.9404 mm above the dispenser datum and the highest at 143.2068 mm.

The discrete element solver evaluated initial contact using both the original G140-L04 geometry and the 18 Hz, five-tooth inclined staircase. Its initial vertical offset was 1.25 × cos(115°) mm on both moving halves. Both fixtures gave identical maximum contact overlap for every layout. At full capsule radius, the maximum per layout ranged from 0.09035 to 0.15296 mm. With the inherited startup radius reduction of 0.15 mm per capsule, the maximum was zero. This tests the starting configuration only. Any added reservoir solid, moving neck feature, or change to the startup convention requires its own contact check.

## Reproduction

The saved poses are ready for use directly. Optional regeneration uses the archived sibling studies stairs_261231_0101 and feeding_261230_1529. From the Life directory, the following commands generate and check a fresh timestamped copy. Choose a minute with no existing output of the same name.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=staging_261231_1226/input
TAG=$(date +%y%m%d_%H%M)
drum_trials_261229_1637/.venv/bin/python -B "$D/reserve_builder_261231_1227.py" "$TAG"
Isetta_261216_1203/.venv/bin/python -B "$D/reserve_contacts_261231_1227.py" "$D/reserve_$TAG.json"
```

Packing used MuJoCo 4.2.0 and NumPy 2.6.0 with two worker processes. Contact checks used NumPy 1.26.4, SciPy 1.17.1, and a C++17 compiler. The SHA-256 digest of the saved JSON file is `89df78c56d692795095a2699ed45d8c30742c6a9329556211b5f3a866cdbb4d5`.
