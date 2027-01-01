# Direct chute with the R71 drum

[Open the 3D assembly](direct_r71_261229_2340.step) • [See the measured gaps](direct_checks_261229_2340.json)

![Front and side sections cut from the level inspection model](direct_sections_261229_2340.png)

The drum shaft is level, and the illustrated pocket is at the loading position. The assembly is an unprinted geometry reference for inert pieces. Actual feeding and damage rates remain unknown.

- The shaft runs from front to rear along Y. X points right and Z points up when viewed from the front. The shaft center is the origin. The pocket measures 4.25 mm along the shaft, 8.25 mm across its floor, and 7.65 mm deep at its center.
- In the front view, the left side slopes from X = −17 at Z = 52 to X = −8.2 at Z = 23. The right side slopes from X = 15 at Z = 52 to X = 5.7 at Z = 26. These short vertical exits leave 13.90 mm between the walls directly above the drum. The offset remains intentional.
- In the side view, the guide plates leave 30.4 mm at Z = 50. They converge to 5.10 mm at Z = 28 and then run parallel down to Z = 22.6. This model pairs that guide spacing with R71 only.
- The cup covers the joint beside the 28 mm neck. Two lips narrow the front-to-back opening to 23.8 mm over 4 mm of height. The 40 mm reservoir and removable lid are included. The cup would need an external clamp. It has no bottle threads.

## What the checks establish

The script checks for overlapping parts at the loading position, checks the swept cylinder against both covers, guide wedges, and side walls, and reopens the exported solids. Probes 0.01 mm either side of each sidewall and taper confirm the selected slopes. All 16 solids reloaded. Computer-aided design clearances assume exact dimensions and a centered rotor.

| Nominal clearance | Millimeters |
| --- | ---: |
| Drum to housing, radial | 0.50 |
| Drum to each flat cover, axial | 0.40 |
| Drum to lower edge of each taper | 0.60 |
| Taper edge to adjacent wall | 0.25 |
| Keyed bore to centered shaft | 0.15 |

The model provides 0.25 mm of side relief to remove each guide from the walls. The simulation uses idealized edges that meet the walls. Smooth cylindrical parts replace the faceted dynamics surfaces. The 0.40 mm nominal gap at each end allows the pocket to move axially. Confirm alignment, fit, and empty rotation before any mechanical testing. No motor, powered vibration, external clamps, plate screws, or sensor is shown. Surface roughness, tolerances, and deflection could consume these allowances.

## Rebuild

Run the scripts below with Python 3.11 and CadQuery 2.8.0. The renderer also uses NumPy, SciPy, Numba, and Pillow. Start from the extracted folder and keep the geometry and drawing scripts together. New outputs carry minute-resolution timestamps. The renderer chooses the newest assembly unless passed a STEP file as its first argument.

```sh
python direct_261229_2339.py
python sections_261229_2340.py
```
