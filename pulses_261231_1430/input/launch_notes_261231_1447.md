# Initial conditions for taller saw teeth

[Isolated poses](isolated_poses_261231_1447.json) · [Analytical bounds](isolated_bounds_261231_1447.csv) · [Bottle layouts](matched_piles_261231_1445.json) · [Packed poses](matched_checks_261231_1445.csv) · [Initial overlap](matched_overlaps_261231_1445.csv)

## Single capsule

Use the 24 horizontal poses in `packs`. They reproduce the four positions and directions in the existing matrix for each of the six H24 profiles with a new common center height of 40.4 mm. The optional 48 entries in `additional` have eight more orientations per profile, including mirrored starts. The seed field is a deterministic pose index, not a random draw. The signature includes the pill profile and its world pose. Each `q_before_offset` now represents only the one capsule in the corresponding `q`.

At 6 mm relief, the prior 40 mm release clears the saws. At 7.2 mm, a 40 mm release can overlap. A specific example uses the size00 capsule angled 40°, an eight-tooth saw with the right rail staggered by half a pitch, 1.8 mm center gap, 1.40 bank slope, and a right-side launch displacement of +2.4 mm. At x = 5.7695 mm and y = −50.2766 mm, the lower capsule surface is at 35.7202 mm. The crest is at 35.8870 mm. The vertical interference at that point is 0.1668 mm. This is a launch geometry check, not an impact or shell deformation calculation.

**The 40.4 mm release clears all 72 poses** for the specified envelope. The calculation assumes a zero longitudinal displacement at time zero, a 6 mm rise over 45.425 mm, an exit datum of 27.48 mm, 2–8 teeth, center gaps 1.8–5 mm, bank slopes 0.60–1.40, a 5.03 mm rim radius from the midline, and vertical travel up to 2.4 mm at launch. The upper wings are stationary at launch with the lowest point at 45 mm. A moving wing, a different datum, or different launch positions require a new check.

For each half, bound every tooth from above by the rising baseline plus half of the relief and the maximum vertical travel. Add the smaller of the steepest allowed bank and its horizontal cap. The [bound calculation](isolated_checks_261231_1447.py) checks the capsule segment and rounded ends against both supporting planes. Separation from either plane at each half is sufficient. No tooth pitch or phase needs to be sampled. Maximum required release heights are 39.599 mm and 40.199 mm for 6.0 and 7.2 mm relief respectively. At 40.4 mm, the conservative spare vertical margin is at least 0.201 mm below, 0.320 mm to the idle shelf, and 2.82 mm to the fixed side supports.

## Paired bottle layouts

Seeds 155621 through 155624 each have all six profiles in the usual order. The 24 signatures differ from the 756 earlier archived layouts. All 383 centers are distinct at seven decimals in mm and differ from all 12,088 earlier centers. No packing warnings occurred. The BE1 fill for seed 155622 retained 15 capsules. The 16th extended above the modeled lid after packing. The other 23 fills retained 16 each. These layouts are unchanged across compared designs. Use four paired seed groups when assessing variability.

The largest initial contact overlap per fill at full capsule radius was 0.09240–0.15563 mm. Under the inherited 0.15 mm radius reduction at startup, all 24 had zero overlap in the G140-L04 and inclined fixtures. The lowest tip was 87.9288 mm above the dispenser datum. No dispensing runs were performed to generate or assess these inputs.

## Reproduction

The saved inputs can be loaded directly. Optional regeneration from the Life directory uses the archived sibling folders feeding_261230_1529, stairs_261231_0101, and staging_261231_1226. Use a minute with no prior run of these scripts. Files are never overwritten.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pulses_261231_1430/input
TAG=$(date +%y%m%d_%H%M)
drum_trials_261229_1637/.venv/bin/python -B "$D/matched_builder_261231_1445.py" "$TAG"
Isetta_261216_1203/.venv/bin/python -B "$D/matched_contacts_261231_1445.py" "$D/matched_piles_$TAG.json"
Isetta_261216_1203/.venv/bin/python -B "$D/isolated_checks_261231_1447.py"
```
