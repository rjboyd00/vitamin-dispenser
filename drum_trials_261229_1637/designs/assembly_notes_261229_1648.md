# Trial heads for the single-pocket drum

**Use inert test pieces only.** Start with the empty mechanism and check that it turns freely by hand. The trial heads have no count sensor, timer, powered drive, or bottle retention. The smooth socket is a conceptual spacer. The bottle in the assembly is for scale. Leave it off.

## Choose one matched set

The 3MF plates contain separate, oriented parts at millimeter scale. Each folder also has individual meshes under `print`, an editable STEP assembly, the exact trial settings, a geometry report, and a separate dummy. All assemblies show the pocket facing up.

| Test head | What changes | Files |
|---|---|---|
| Elbow arm · 23.4 × 8.56 mm | A sloping roof directs capsules toward the left wall. A beveled paddle sweeps the rear half of the funnel. The 24.6 mm groove runs through the barrel. | [11-part plate](elbow_arm_261229_1646/plate_261229_1647.3mf) · [Assembly](elbow_arm_261229_1646/assembly_261229_1646.step) |
| Slant Y · 23.4 × 8.56 mm | A lower roof covers the inlet. The rear hub retains the shaft. The model has no paddle or shaker hardware. | [10-part plate](slant_y_261229_1647/plate_261229_1647.3mf) · [Assembly](slant_y_261229_1647/assembly_261229_1647.step) |
| Short cup · 11 × 7.8 mm | The original symmetric funnel and paddle feed a 12.5 mm pocket with closed ends. The full barrel stays 24.6 mm long. Check the bridge over the pocket in the slicer. | [11-part plate](shortcup_261229_1646/plate_261229_1646.3mf) · [Assembly](shortcup_261229_1646/assembly_261229_1646.step) · [Barrel only](shortcup_261229_1646/print/barrel_261229_1646.stl) |

Each plate needs up to 210 × 206 mm before margins or brims. Review fit and supports in your slicer. The round dummies may need support. Their surface, mass, and friction may differ from the simulation.

## Hardware

All dimensions below are millimeters. M3 indicates a metric screw with 3 mm nominal diameter.

- Use six M3 × 40 socket screws with six hex nuts for the frame, four M3 × 14 low-head screws for the base (heads up to 6.9 wide and 2.6 high), two M3 × 12 screws for the spacer, and one M3 × 6 flat-point set screw for the rear hub.
- Elbow arm and Short cup also use two M3 × 16 guide screws, two 5 × 3.2 × 6 sleeves, and two 9 × 3.2 × 0.8 washers. Dimensions are outside diameter, bore, and length or thickness.

## Assembly and first motion check

1. Check the D-shaped shaft in the drum and rear hub. Test the 2.64 mm pilots and tap for M3 where needed. The models omit screw threads.
2. With the dial facing you, fit the drum between the left and right walls. The roof on each asymmetric head comes from the right. Fit the plates and snug the six long screws evenly from the front. Each new front plate closes the original inspection holes.
3. Point the drum pocket and dial arrow up. Insert the shaft from the front. Fit the rear hub marked `crank` and secure its set screw against the flat. Leave the rotating parts free of the plates.
4. On the two paddle heads, pass the paddle through its matching rear slot and engage the crank pin in the horizontal slot. Insert the sleeves at the vertical slots. Seat washers and screws against the sleeves so the yoke can slide. Slant Y skips this step.
5. Fasten the base from underneath. Slide in the tray. Turn the dial clockwise by hand, then try one inert dummy. Stop if it binds. Check for a missed drop or a trapped second dummy before trying a larger pile.

**Slant Y test conditions.** The extra triangle marks the starting angle, 65° counterclockwise from the top. The simulation pauses 80 milliseconds at 0° and 130 milliseconds at 180°. It assumes continuous sinusoidal vertical acceleration and cosine acceleration along the shaft at 18 hertz, each peaking at 1.9 times gravity. The printed head alone cannot reproduce that motion.

The geometry checks cover nominal clearances and file integrity. The parts have not been physically tested. None of the heads has demonstrated reliable dosing.
