# Fresh numerical validation piles

The [48 saved starts](validation_261231_0017.json) cover the same 12 long capsule profiles with four new random seeds, 155301 through 155304. Each retained 16 capsules. Each seed is shared by all 12 profiles. The set supports matched comparisons, with four new arrangements for a given profile. It is not physical validation.

| Insert | Piles | Length (mm) | Diameter (mm) |
|---|---:|---:|---:|
| H22 | 24 | 21.22–21.80 | 7.44–7.60 |
| H24 | 24 | 23.06–23.52 | 8.34–8.56 |

The generator used the archived G140-L04 packing setup and its gravity settling routine in MuJoCo 4.2.0 with NumPy 2.6.0. The integration interval was 0.25 ms and the friction parameter was 0.30. None of the 372 starts from the benchmark, fresh, extended, or previous holdout files shared a signature or capsule center layout with a new pile. All 768 new capsule centers were distinct from one another and from all 5,948 archived centers, rounded to seven decimal places in mm. The checks compare input poses only. They do not establish statistical independence of within-pile outcomes.

[Settling checks](packing_checks_261231_0017.csv) found no MuJoCo warnings, with maximum packing penetration of 0.03145 mm. The minimum capsule tip height in the dispenser coordinate system was 87.916 mm. [Initial contact checks](validation_overlaps_261231_0018.csv) used the previous study's kernel for a single force sample on the original geometry and the moving +1.50 mm V at its starting phase. At full radius the computed maximum initial overlap per pile ranged from 0.09230 to 0.14513 mm. Starting with the existing 0.15 mm radius reduction removed that initial contact overlap for all 48 piles. The two contact models and their overlap measures differ. These checks do not evaluate transfer geometry changed later, subsequent overlap, or dispensing.

## Reproduction

The saved piles can be consumed directly. To regenerate, use the two original Python environments from the Life directory. The scripts reference the adjacent, unchanged feeding_261230_1529 folder, including its original pack_holdout and check_holdout modules and geometry. No feeder outcomes inform pack generation. Use a new minute for reruns since the scripts create timestamped outputs exclusively.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=inlet_study_261231_0017/input
drum_trials_261229_1637/.venv/bin/python -B "$D/validation_packs_261231_0017.py"
Isetta_261216_1203/.venv/bin/python -B "$D/check_validation_261231_0018.py" "$D/validation_261231_0017.json"
```

Use the newly printed JSON path in the second command to check regenerated piles. The original saved file has SHA-256 digest `6703f636e17715fe0b22f2b1ff4d51809a4ee9a2093d426d9e56a2c730d2aaa9`.
