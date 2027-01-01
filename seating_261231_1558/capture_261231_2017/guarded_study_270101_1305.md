# Shared drum, guarded staircase, and catch cup

**Keep the 2 mm stair support and the captive cup for the next inert bench study. Keep the three shared inserts as candidates.** The support blocked an unexpected path beneath the stairs. The shared inserts stalled less often in two separate panels. None of the configurations is ready to dispense a dose.

[Watch the staircase comparison](clutch_270101_1243/gap_270101_1255.mp4) · [Watch the double and partial-cup failures](cup_motion_270101_1243/replay_270101_1251.mp4) · [Inspect the updated parts](cup_270101_1243/bench_270101_1253.md) · [Inspect the common drum and inserts](start_here_270101_1241.md)

![Guarded bed and cup](cup_270101_1243/guard_view_270101_1253.png)

## What changed the decision

- **Staircase.** A thin tablet could fall between the moving sides, pass the shaft end, and escape without a drum command. Closing the gap under the shaft can trap it. The center support prevented under-stair falls on the matched panel, from 61 to zero in 276 ordinary starts. Only 19 of the supported starts passed every check. [Mechanism study](clutch_270101_1243/mechanism_270101_1300.md)
- **Pocket.** Three printable insert profiles covered 3,906 of 12,684 library meshes in the ideal static test at an assumed ±0.10 mm span uncertainty. This is a screening result. The three profiles cannot serve all shapes. [Dimensions and eight combinations](clutch_270101_1243/inserts_270101_1303.md)
- **Cup.** The centered tray retained 94 of 94 simulated arrivals in 92 selected historical releases. A pulled-out cup caught just one in each of two double arrivals. The new slide physically blocks the tested pulled position if manually locked. Weight alone cannot detect the lost second tablet. [Cup tests](cup_motion_270101_1243/notes_270101_1252.md) · [Weighing and fault logic](weighing_270101_1243/weighing_270101_1250.md)

## Do the shared inserts work on other tablets?

Each panel used 36 distinct shapes, 12 per insert, and 432 matched starts per design. The two panels do not share any of those 36 shapes or starting positions. The first panel includes 11 shape classes by design. The second draws randomly without replacement from the remaining eligible rows for each family and includes five shape classes. Both use the same common drum and the same sensor and drive assumptions.

| Geometry and solver setting | One exit | Stalls | All checks passed |
|---|---:|---:|---:|
| First panel, custom inserts, 62.5 µs | 181 | 16 | 47 |
| First panel, shared inserts with custom length | 221 | 0 | 42 |
| First panel, shared inserts throughout | 228 | 1 | 47 |
| Second panel, custom inserts, 31.25 µs | 246 | 12 | 65 |
| Second panel, shared inserts with custom length | 252 | 3 | 57 |
| Second panel, shared inserts throughout | 253 | 1 | 55 |

All counts use 432 attempts per row. No double crossings were observed in these rows. The second panel's shared design withheld 178 turns and turned empty once. Stalls are included in the attempt outcomes. Neither panel includes repeated dosing cycles, the actual cup, or full-bottle pressure. Each new attempt starts from rest with one, two, or five pills.

**The stall reduction repeated. The large gain in single exits did not.** On the second panel the shared design gained 34 singles and lost 27 compared with the custom design. The paired change was +1.62 percentage points, with a descriptive 95% interval of −3.47 to +7.41. For full passes the difference was −2.31 points, with an interval from −5.09 to +0.46. Exact axial adjustment of both stops gave 252 single exits versus 253 when using the three family lengths. The estimated difference was +0.23 points in favor of sharing, with an interval from −2.55 to +2.78. The shape set and step changed together, so they cannot separately explain differences between panels.

[Second panel totals](clutch_270101_1243/transfer_270101_1301.csv) · [Paired intervals](clutch_270101_1243/replication_270101_1301.csv) · [All second-panel trials](clutch_270101_1243/holdout_270101_1300.csv.gz)

## Separate long-running screen

A [read-only snapshot](clutch_270101_1243/comparison_270101_1302.csv) included 235,712 matched simulations from 254 case and mass combinations, representing 251 meshes, four starts per load, four loads, and all 58 earlier candidates. The stored campaign had 236,000 records when checked. The other records were excluded because their groups were incomplete. This screen uses an older detector, different hardware, no current interlock, and a coarser 250 µs step. The selected cases and first rounds are for exploration. The two studies should not be pooled.

The older line with an individually sized straight pocket and matching throat, without forks, led the equal-weight ordinary-load average at 17.11% strict passes versus 12.53% for the standard wing line. The advantage came entirely from the one-pill condition, 41.14% versus 23.95%. With two pieces the rates fell to 9.81% versus 12.05%, and with five to 0.40% versus 1.59%. Overall stalls increased from 12.77% to 20.00%. The detector can miss the bypass described above. The geometry deserves further study with a separate follower restraint. This is not an overall winner.

## Scope of the files

This kit is for inspection with inert blanks and power removed. It includes a rotor, inserts, upper stops, bed alternatives, and a removable guarded cup. The extended bed needs a shifted rear wall and slotted stair tips. The parts do not constitute a complete machine. The lock is manual. The separate support, electrical sensors, scale calibration, fit under load, reliable counting, and closed-cycle operation remain unverified. No prototype has been printed or physically tested in this study.

[Reproduction and limitations](clutch_270101_1243/reproduction_270101_1304.md) · [Earlier drum kit](start_here_270101_1241.md)

