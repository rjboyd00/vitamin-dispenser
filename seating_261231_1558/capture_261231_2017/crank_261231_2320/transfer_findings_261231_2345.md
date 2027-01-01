# The triangular tablet wedge

**The counter can register one correct drop while a different tablet stops the feeder.** In the matched replay, the broad face of a 15 × 7 × 4.4 mm triangle reached 89.5° from horizontal. Its edge became trapped between the last moving tooth and the stationary entry ramp. The simulated separation was 4.28 mm at 2.330 seconds. A soft contact solver allows small overlaps. This observation does not establish actual compression or damage.

[Download the replay and both four-part transfer models](https://github.com/rjboyd00/vitamin-dispenser/raw/f3f4d3cd653c9a510d10b26f133b160683642778/seating_261231_1558/capture_261231_2017/crank_261231_2320/transfer_replay_261231_2345.html). Open the saved HTML in a browser, click **Start**, then **Play slowly**. Change the right-hand selector to compare relief before and after the tablet is trapped. The animation projects the 3D body poses, with an end view that follows the tablet. The model download is inside the replay.

## What to carry into a fixture

Test the original against a 1.8 mm gap, a 2 mm higher stationary strip, and a 0.5 mm lower entry lip. This geometry helped the small teardrop reach the guide. Keep the parts replaceable. Neither version is ready for automatic dispensing. These models are only the transfer surfaces. The trial requires the rear support changes in the guide.

| Paired test, 132 starts each | Original | Modified |
|---|---:|---:|
| All requests passed at 125 µs | 38 | 41 |
| Upstream stops at 125 µs | 26 | 6 |
| All requests passed at 62.5 µs | 28 | 43 |
| Upstream stops at 62.5 µs | 30 | 8 |

The same starts were used at both time steps. The 95% paired family bootstrap interval for the improvement was −6.8 to +12.1 percentage points at 125 µs and +3.0 to +19.7 at 62.5 µs. Changing the time step changed 38 of the 132 modified results. A single tested size represents each of the 22 families. The 12,773-case extension still needs production coverage.

A half-millimetre lower entry lip prevented a prolonged wedge in a matched triangle approach. It failed to release the triangle after contact locked. In the fresh starts, the modified triangle passed 3 of 6 and 1 of 6, compared with 3 of 6 at both settings on the reference. The teardrop improved from 0 to 3 of 6 at both settings. Diamond results changed in opposite directions. This points to an upstream improvement with unresolved problems in the guide, sensing, and tablet separation.

Two deliberately mixed loads produced false confirmation of a beveled tablet in the trial. The proposed shaft sensor is a passive warning test. It cannot identify the tablet, authorize a retry, or guarantee release.

## Recheck the observations

Download the [drive data page](https://github.com/rjboyd00/vitamin-dispenser/raw/21553c67537af59535aea099194dcb450bb1483d/seating_261231_1558/capture_261231_2017/crank_261231_2320/drive_data_261231_2342.html) and the [comparison data page](https://github.com/rjboyd00/vitamin-dispenser/raw/e0eef9d9dd4b494b584d5fc5f673a411c3967c2b/seating_261231_1558/capture_261231_2017/crank_261231_2320/comparison_data_261231_2342.html). Open each locally and save its archive. Extract both in the same folder and run `python3 guard_261231_2341.py` with NumPy. The archives contain the raw records, inputs for the comparisons, and an analysis guide. Full physics regeneration needs the original project dependencies. The [renderer](render_261231_2345.py) makes the video from the replay using Node, Python, Pillow, macOS fonts, and FFmpeg.

Measured friction, drive torque, sensor response, and print tolerances remain outstanding. Test with inert blanks and independent video of the receiving cup.
