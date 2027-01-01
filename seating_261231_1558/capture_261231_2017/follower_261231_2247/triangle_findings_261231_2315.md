# Why the triangular tablet gets stuck

**Keep the pad and gate adjustable for the first fixture.** The roller brake helped free selected jams and did not improve the overall sequence score across the 22 tested shape families. There is no validated one-size-fits-all design.

[Download the interactive replay and evidence](https://github.com/rjboyd00/vitamin-dispenser/raw/f7f5310707af9dc746d27fbbc35a92cdd5aa7e8d/seating_261231_1558/capture_261231_2017/follower_261231_2247/triangle_trials_261231_2314.html). Open the downloaded HTML file in a browser. Select **62.5 µs** to see a failure that survives the change. **Save data and checks** in the replay exports the compressed command logs, analysis notes, comparison tables, model changes, and verification script.

![Four views of the second tablet at 240 milliseconds](pad_contacts_261231_2313.svg)

### What happened at the entrance

The tips can fit side by side. In one replay the second tablet was already 8.97 mm inside the pocket. The original 8 mm pull could not clear that much overlap even with perfect grip. A third tablet touched the pad at about 125 milliseconds and the pad lost contact with the second around 126 milliseconds. The pad was still loaded when the optical interlock stopped the cycle.

On this 15 × 7 × 4.4 mm triangle the test pad shortened from 8.10 to 3.15 mm and pulled back 12.95 mm. A separate trial used the existing roller as a temporary upstream brake. In 11 deliberately selected jams, the combination cleared 10 at a 125 microsecond solver step, 8 at 62.5, and 8 at 31.25. Those 11 restarts include related cases. The fresh triangle series passed all three requests in only 2 of 8 starts at 125 microseconds and 1 of 8 at 62.5. The guide upstream of the roller was a frequent stopping point.

Across 44 paired starts in the multi-shape panel the combination passed 10, versus 11 for the original. It gained two and lost three. Resampling the 22 families gave a 95% interval of −11.4 to +6.8 percentage points for that change. The study is exploratory. These figures cannot estimate the reliability of a printed device.

### New pad comparison without the brake

Three new starting arrangements for each of 22 shapes and each load. A two-piece test requires both pieces to dispense correctly. With five loaded, three requests must succeed in sequence. Early stops and solver warnings remain in the denominators.

| Pad | Last two | Five loaded | Total | Wins / losses vs original | Solver flags |
|---|---:|---:|---:|---:|---:|
| Original | 26/66 | 10/66 | 36/132 | 0 / 0 | 28 |
| Long stroke, flat | 25/66 | 9/66 | 34/132 | 4 / 6 | 28 |
| Long stroke, 8° face | 25/66 | 7/66 | 32/132 | 2 / 6 | 30 |
| Shorter contact, 8° face | 25/66 | 7/66 | 32/132 | 2 / 6 | 29 |

For the triangle, the original and shorter tip passed 1 and 2 of the same 6 starts. For the diamond the original passed 2/6 and the longer flat pad passed 3/6. The teardrop passed 1/6 in all four designs. These are small counts for one modeled size of each shape.

The short-contact design's paired change was -3.03 percentage points. The 95% interval across the 22 families was -7.6 to 0.8 points. A force multiplier in an earlier screen had no effect in the active drive mode. The duplicate is identified in the logs and excluded here.

### Floor, guide, and sensor checks

* A 0.65 mm chamfer on the sliding floor and a change from tapered to parallel pocket walls gave no clear improvement on the 44 matched starts. A square-edged floor is the simpler reference. After the floor opens, two side guides and the end stop can still support a turned tablet.
* The stationary housing must keep the same modeled mass properties when changing unused guide meshes. This made four previously divergent control pairs replay identically. The shoulder tests still had frequent guide stalls.
* Adding 0.12 mm to the blade reading reduced passing two-piece sequences from 6/22 to 2/22. Shifting the optical beams alone left the score at 6/22. A hypothetical 0.02 mm residual switch bias recovered 6/22. Measure real switch offsets and preserve the fail-closed interlock.
* In one deliberate mixed load, a 23.06 mm capsule passed the optical checks for a 25 mm softgel. All seven variants replayed that same wrong-piece confirmation. A beam count cannot establish identity.
* These are rigid-body simulations. One representative per family includes diamond, teardrop, kite, pear, shield, and trapezoid. The 12,773-case full-feeder sweep of these revisions remains outstanding. Prior catalog tests started closer to the pocket.

### First bench test

Use inert triangular blanks and a transparent guide. Compare both pad lengths with the roller free and restrained. Film the marked second and third pieces from above and measure which piece the pad holds as the gate starts to close. Check the actual exit count and inspect each blank for damage. Repeat with the third piece farther back and crosswise. No physical performance has been verified.

The accompanying report supersedes the earlier replay, which described the pad as floating. The active pad is vertically driven and uses a 0.10 N downward command. The evidence export contains 8,864 scored command rows including repeated controls, restarts, and sensor perturbations. They are correlated. The exported Python check verifies the comparisons from those records. Running the physics again requires the earlier simulator workspace.
