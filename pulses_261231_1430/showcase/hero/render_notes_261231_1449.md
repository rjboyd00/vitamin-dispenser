# Opening cutaway

The camera orbits the 8-pitch rail system with 75% stagger. All 16 capsule poses, both rail positions, both shelf wing positions, and the drum rotation come from the archived BI1 run with seed 155614. The film shows the opening 1.34 seconds of simulation. The first 0.25 seconds play at one eighth speed. The rest plays at one quarter speed. It ends with the first capsule in the pocket.

The cutaway removes near-side walls, hides one outrigger, and leaves a thin ring of the near drum end disc to show the pocket. The bottle follows the simulated radii in a smooth half-section. Rounded edges, neck ridges, colors, capsule seams, lighting, and the backdrop are visual details. This is an illustration of a simulated mechanism. Physical fit and performance are unverified.

[3D scene and frame generator](hero_261231_1448.py) uses headless Blender with Metal and the [archived solver trace](../../loaded_video/pitch_layout_261231_1443.npz). [Background and encoding](grade_261231_1448.py) takes the rendered PNGs and creates the silent H.264 movie at 1280 × 720, 25 frames per second. From this directory, set PYTHONPATH to ../../loaded_video, run the generator, then run the encoding script with --video using the Isetta Python environment. Use a fresh timestamp to preserve prior movie exports.
