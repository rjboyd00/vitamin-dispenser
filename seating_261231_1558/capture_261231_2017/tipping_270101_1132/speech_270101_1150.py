"""Make local speech stems, with no sound output to the desktop."""
from pathlib import Path
import subprocess,json
root=Path(__file__).resolve().parent
work=root/'narration_270101_1150';work.mkdir(exist_ok=True)
story=[
 [
  "The current design",
  "Walk, flatten, release",
  "01  /  Current cutaway",
  "The two colored rails take turns lifting tablets. The red roller tips the leader flat, and the green floor slides away under it.",
  "now",
  0,
  1,
  "Model 9013   •   Five tablets   •   Seed 602"
 ],
 [
  "The first idea",
  "One pocket in a drum",
  "02  /  Concept animation",
  "We started with an upside-down bottle and a rotating pocket. The hard part was getting exactly one capsule into that pocket every time.",
  "drum_cycle_",
  0,
  7.7,
  "Early geometry   •   Intended motion"
 ],
 [
  "Filling the pocket",
  "A pile can hold itself up",
  "03  /  Bottle feed",
  "Watch the neck of the bottle. One capsule can wedge across the opening. We tried slopes, vibration, axial motion, and a sweeper.",
  "timed_feed_",
  2,
  14.5,
  "Two early feeds   •   Same starting fill"
 ],
 [
  "The walking staircase",
  "Your staggered teeth",
  "04  /  Opposing rails",
  "Your sketch suggested a way to move pills uphill. We offset the teeth and put the rails half a cycle apart. Tooth spacing changed how far the same capsule traveled.",
  "pitch_261231_1441",
  0,
  14.8,
  "Four pitches   •   One capsule per track"
 ],
 [
  "Managing the pile",
  "A shelf at the inlet",
  "05  /  Supply",
  "A pile behaves differently from one capsule. We varied the shelf on each side of the hopper to control how many tablets reached the stairs together.",
  "hopper_pair_",
  1.2,
  15.2,
  "Original wings and one raised ledge"
 ],
 [
  "The turning point",
  "Four tablets, one request",
  "06  /  Drum failure",
  "Here, four tablets escaped during a single drum cycle. That failure pushed us toward a pocket where we could hold the next tablet back before opening the floor.",
  "four_exits_",
  4.4,
  14.8,
  "One failure example   •   Earlier drum"
 ],
 [
  "Separating the faults",
  "What if it is already seated?",
  "07  /  Discharge fixture",
  "We tested the pocket separately. Across three starts for each of 311 models, the flat sliding floor cleared 931 of 933 trials. Two placements started with overlapping parts.",
  "release",
  0,
  1,
  "Example comparison   •   Tests 09 and 12"
 ],
 [
  "Resetting the gate",
  "The next tablet matters",
  "08  /  Holdback",
  "Look at the purple pad on the second request. The original pad leaves two tablets together. A shorter, tilted pad with more travel separates them in this run.",
  "reset",
  0,
  1,
  "Model 9013   •   Same starting pile"
 ],
 [
  "Crossing the gap",
  "Three fingers per side",
  "09  /  Transfer",
  "We saw thin tablets slip underneath the end of the staircase. Three narrow fingers on each side bridge the gap. We also smoothed the first two teeth to reduce trapping.",
  "comb",
  0,
  1,
  "Cutaway   •   Fixed fingers and moving rails"
 ],
 [
  "Finding the jam",
  "An upright triangle",
  "10  /  Guide failure",
  "This triangle stands almost perfectly upright. A second tablet arrives behind it. The pair stops under the roller before the first tablet can reach the pocket.",
  "jam",
  0,
  1,
  "Model 9013   •   Five tablets   •   Seed 601"
 ],
 [
  "Turning the tablet",
  "Give the roller more reach",
  "11  /  Controlled comparison",
  "We placed a tablet on its edge. With no roller, none of 25 matched starts arrived flat. With the longer roller, 24 arrived flat and 21 passed the full check.",
  "edge",
  0,
  1,
  "Same starting pose   •   62.5 µs steps"
 ],
 [
  "Beyond triangles",
  "A different shape changes the test",
  "12  /  Shape panel",
  "We tried twenty two shape families, including capsules, diamonds, and teardrops. A clean first release does not tell us whether the next two requests will work.",
  "shapes",
  0,
  1,
  "Selected first requests   •   Shape proxies"
 ],
 [
  "Testing the result",
  "A promising lead",
  "13  /  Matched trials",
  "Both rollers passed 167 first requests. The longer roller finished ten more complete sequences, but the estimated difference still includes zero. We have not proved an improvement.",
  "chart",
  0,
  1,
  "41 models   •   Three starts   •   Two loads"
 ],
 [
  "What I would build",
  "Start with the guide",
  "14  /  Next experiment",
  "I would test the short and long rollers on the same clear guide. Film upright triangles and measure where they stop. The complete dispenser still needs physical validation.",
  "finish",
  0,
  1,
  "Simulation only   •   No bench results"
 ]
]
if __name__=='__main__':
    for i,e in enumerate(story):
        a=work/f'speech{i+1:02}_270101_1150.aiff'
        if not a.exists():
            words=e[3].replace('311','three hundred and eleven').replace('931','nine hundred and thirty one').replace('933','nine hundred and thirty three').replace('167','one hundred and sixty seven')
            subprocess.run(['say','-v','Samantha','-r','168','-o',str(a),words],check=True)
        print(i+1,subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(a)],text=True).strip(),flush=True)

