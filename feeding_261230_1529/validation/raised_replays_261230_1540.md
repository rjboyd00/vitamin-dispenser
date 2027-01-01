# Isolated capsule replays

**The moving staircase carried each of these three selected capsules into the open pocket.** The identical locked geometry did not advance any of them beyond its settled position. These are illustrative replays of favorable numerical cases. They do not establish the yield of a loaded bottle or an operating dispenser.

The single-capsule simulation uses normal gravity throughout, no enclosure vibration, no followers, and the drum held open. An initial release from rest at Y = −58 mm and Z = 39 mm allows settling for 0.500 s. The motion then ramps up over 0.100 s. Both halves orbit at 17 Hz with 2.7 mm radius in opposite phases. There are four nominal tooth pitches with a half-pitch offset on one side, a 2.8 mm center gap, and 5 mm of nominal rise. Motion was prescribed. The mechanical drive, actuator loading, and practical print fit remain untested.

| Starting pose | First nose at inlet, absolute time | Time classified seated | Moving | Locked | Production summary |
|---|---:|---:|---|---|---|
| BA1, 0°, X = 0 | 2.88270 s | 0.44365 s | [Trace](raise28_261230_1539.csv) | [Trace](raise_lock_261230_1539.csv) | [Pair](raise_summary_261230_1539.csv) |
| BA1, 70°, X = −1.4 mm | 1.56345 s | 1.77130 s | [Trace](tilted_raise28_261230_1539.csv) | [Trace](tilted_raise_lock_261230_1539.csv) | [Pair](tilted_raise_summary_261230_1539.csv) |
| Size 00, 0°, X = 0 | 2.50000 s | 0.56775 s | [Trace](size00_raise28_261230_1539.csv) | [Trace](size00_raise_lock_261230_1539.csv) | [Pair](size00_raise_summary_261230_1539.csv) |

Every trajectory contains 1,751 samples at 2 ms intervals, from release through 3.500 s. The underlying step is 25 microseconds. The t column gives absolute time in seconds. The x, y, and z columns give the capsule center in millimeters. The ux, uy, and uz columns give its unit axis. The y1, z1, y2, and z2 columns are the translations in millimeters of the two finger groups. Summary lip_time is relative to the start of actuation, so it is 0.500 s less than absolute time. Seat_seconds accumulates all classified time in the pocket. No discharge is attempted in this check.

[Capture script](capture_261230_1539.py) compares the instrumented executable with the original production executable. All output fields matched on each of the six runs. For the three moving runs, the fields also matched the archived u5t4stagger17 rows apart from the renamed variant. Each pair of sampled trajectories matched exactly through 0.500 s. To reproduce the first pair, run the capture script with no arguments. Use --tilted for the second pair or --size00 for the third.

## Clearance and slot comparison

[Raised design checks](raised_checks_261230_1540.csv) · [Script](raised_clearance_261230_1540.py) · [Projection method](movement_261230_1536.md)

All 31,708 directed moving-piece comparisons over both cassettes and 14 moving designs from raise12 through raise_wide had positive geometric separation, with a minimum bound of 0.20 mm. The locked design has no moving fingers. All five numerical slot widths were verified. At 1.2, 2.8, 4.4, 6.0, and 7.2 mm, the new family preserves the same tread planes over their shared area. The outer edge heights agreed within 10⁻⁹ mm and the bank slopes were identical. This corrects a coupled height change in the earlier fixed-width panel. It does not ensure that capsules avoid trapping or that the ideal motion survives physical tolerance.
