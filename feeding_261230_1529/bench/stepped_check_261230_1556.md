# First check of the stepped V

**No hardware tests have been run.** The [dimensioned drawings](rail_drawing_261230_1558.pdf) show both sizes. These files are static contact surfaces from the five-step +1.50 mm design. Each pair contains two separate solids. A drive, holder, side supports, bottle, outlet, and drum are absent.

| Blank diameter | Printing file (millimeters) | Editable pair | Nominal upper mouth | Pair length |
|---|---|---|---:|---:|
| 8.34 to 8.56 mm | [H24](step_pair_h24_261230_1556.stl) | [H24 solid](step_pair_h24_261230_1556.step) | 10.06 mm | 45.425 mm |
| 7.44 to 7.60 mm | [H22](step_pair_h22_261230_1556.stl) | [H22 solid](step_pair_h22_261230_1556.step) | 9.10 mm | 46.325 mm |

1. Start with **one size** and an inert filled blank. If both sizes are available, try H24 first. Each mesh contains both halves at their neutral positions. Preserve their relative position at 100% size, flat bases down, and teeth up. Measure the width across the two outside faces (18.90 mm nominal) and the clear bottom gap (2.80 mm). Keep both halves parallel with their upstream ends even. A temporary spacer can set the gap. Remove it after fixing the halves to a flat base.
2. Put the low end toward you. Record the blank's diameter, length, and mass. Photograph the top and side with a scale at the first step and at the last step. Start parallel to the groove, then repeat roughly 30° across it, with each end leading. Release without pushing. Does it settle into the V, balance on a ledge, rock across several teeth, or drift sideways? Log observations with the [fit worksheet](fit_log_261230_1546.csv) in new rows marked stepped. Spontaneous upward travel is not expected in a static check.
3. Use the [straight comparison strips](channel_comparison_261230_1546.pdf) if you want to isolate mouth width and sliding. The total added width is relative to the largest modeled diameter for that insert. The mouth is measured where the sloped faces meet the flat shoulders. The actual blank can be smaller.

## What would count as validation?

The moving test needs a fixture with the throat, drum, and surrounding geometry. The simulation uses five 2.7 mm steps with a 0.5 mm drop along each tread, for a net 2.2 mm pitch-to-pitch rise. The two modeled rails follow equal 1.6 mm radius circular paths half a cycle apart at 6 cycles per second. The global shaker is a separate input. These are modeled motions, with no actual motor or force qualification.

Use the [test sequence](test_sequence_261230_1548.md) and [command log](feed_log_261230_1546.csv). Use comparable fills in four conditions, alternating test order. Compare locked and moving halves with the shaker off, then with it on. Film the inlet from above and the side. Log the first approach angle and full seating separately. Check for a nose partly inside the throat when a turn ends empty. Keep stalled runs and every partial feed in the record. Treat five commands as one trial. Keep independent fills for checking predictions after tuning. Inspect inert blanks for shell damage and retain all multiple or late exits. A good static fit does not qualify a dispenser.
