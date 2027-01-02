"""Generate the comparison note from the checked first-request ledger."""
from check_270101_1607 import *
def stage_table(table,columns):
    order=['solo','last2','pile','all']
    out=[]
    for name,title in zip(order,['One','Two','Five','All']):
        t=next(row for row in table if row['subset']==name)
        out.append('| '+' | '.join(map(str,[title,*[t[k]for k in columns.split()]]))+' |')
    return '\n'.join(out)
def build():
    rows=read('paired')
    report=verify(rows)
    stages=counts(rows)
    s=stages[0]
    a=Counter(x['floor_outcome']for x in rows if float(x['floor_trigger_s'])<0)
    b=Counter(x['floor_outcome']for x in rows if float(x['floor_trigger_s'])>=0 and not float(x['floor_released']))
    drum=[x for x in rows if int(x['drum_turn'])>=0 and int(x['drum_lower'])==0]
    assert len(drum)==s['drum_turn_no_exit']
    assert report['max_launch_delta']==0
    assert s['floor_multiple']==s['drum_multiple']==s['floor_solver']==s['drum_solver']==0
    assert s['floor_no_open_exit']==s['drum_no_turn_exit']==0
    assert s['floor_trigger']==s['floor_trigger_no_open']+s['floor_open']
    assert s['drum_seen']==s['drum_seen_no_turn']+s['drum_turn']
    assert s['floor_open']==s['floor_one']==s['floor_confirmed']
    assert list(b)==['veto'],b
    missing=', '.join(f'{k.replace("_"," ")} ({v})'for k,v in a.most_common())
    turn_cases=', '.join(f'{r["case"]} {r["load"]} ({r["drum_outcome"]})'for r in drum)
    return "# Can both assemblies start with the same pile?\n\n**Yes.** In 267 paired launches the original long-roller sliding floor and the rotating raised V drum received identical free-body placements. Both retained their native controller, chamber, feed, and sensor configuration. This controls the starting pile. The mechanisms still see different feeds, different faults, and different deadlines.\n\n[All paired records](paired_270101_1609.csv) · [Losses by stage and load](stages_270101_1607.csv) · [Descriptive 95% intervals](intervals_270101_1607.csv) · [Verification](audit_270101_1607.json)\n\n## Launch and model checks\n\n- One launch per load per model, with one, two, and five identical pieces. The panel covers 45 caplets, 35 ovals, five octagons, three triangles, and one hexagon. All qualify for the thin raised V insert. There are no large capsules or softgels in this comparison.\n- The native floor generator drew orientations and offsets at repeat 611, packed from Z = 66.8 mm with 0.5 mm vertical clearance. Both worlds use a bottle centered on X = 0 and Y = −56.6 mm. The first 17 bottle solids share shape, size, translation, and orientation. We copied the free-body world positions and quaternions directly, without aligning the downstream pockets. We left the drum’s sensor seed at repeat 0. Simulation steps were 62.5 microseconds.\n- Matched fields include the individual mesh vertices in both the source and compiled model, mass, principal inertia, center of mass, inertia frame, geometric transforms, friction, contact parameters, and gravity. The two worlds share zero initial pill velocity. Every initial position was checked against all other primitives. Minimum signed clearance was 0.502 mm to hardware and 0.534 mm between pills. Both preflight states had zero contacts on every launch.\n- The floor settles the load for 0.8 seconds, then uses its own motion schedule and roller. The drum begins the stairs in motion with its rotor rotated −65°. The floor pocket dimensions vary with the model and simulated tolerances. The drum has one 15.48 × 6.77 mm slot with its raised floor 17.70 mm above axis. Fault realizations come from different native models. This test cannot isolate the release mechanism or yield a direct architectural reliability ranking.\n"+f"""
## Sliding floor with the long roller

The trigger failed to fire in {s['floor_no_trigger']} requests. The simulation assigned those starts to {missing}. A further {s['floor_trigger_no_open']} received a trigger and a veto. All {s['floor_open']} openings released one piece through the floor's local exit and produced a confirming signal. There were {s['floor_numerical']} numerical flags. The guide is the first place to investigate.

| Initial pieces | Trials | No trigger | Trigger, no opening | Opened | One local exit | Numerical flag |
|---|---:|---:|---:|---:|---:|---:|
{stage_table(stages,'n floor_no_trigger floor_trigger_no_open floor_open floor_one floor_numerical')}

The floor exit check tracks the whole piece below a local plane 5 mm under the pocket and checks where it fell. Its timer, confirmation, and local position criteria differ from the drum. Warning counts overlap the other columns.

## Moving raised V drum with a 75 millisecond initial jaw closure

The drum's detector registered an arrival on {s['drum_seen']} starts. On {s['drum_seen_no_turn']} of those the controller declined to turn. Inspect why a detected arrival leaves the holdback or pocket obstructed before changing rotation speed or relaxing the interlock. There were {s['drum_pinch']} pinch warnings and {s['drum_stall']} stalls.

| Initial pieces | Trials | No detection | Detection, no turn | Turns | One crossing | Overlap flag |
|---|---:|---:|---:|---:|---:|---:|
{stage_table(stages,'n drum_no_signal drum_seen_no_turn drum_turn drum_one drum_overlap')}

The drum crossing tracks a center passing below world Z = −32 mm. {s['drum_counted_one']} also satisfied its own timed single-exit criterion. The turns without an exit were {turn_cases}. Older control logic labels each end state. These causes are diagnostic labels, with physical behavior still unverified.

## Audit and rerun

The recorded world-frame launch traces matched exactly for all 267 pairs. The floor and drum had {report['floor_fault_inputs']} and {report['drum_fault_inputs']} distinct sensor-input fingerprints respectively. Within every model the one-piece launch is the first piece of its larger launches, and the two-piece launch is the first two of its five-piece launch. All three share one floor sensor draw. Each gets a different drum sensor draw. The native floor builder also resamples the pocket tolerances when the load changes. For model 12541 the three widths are 6.879, 6.717, and 6.771 mm. Load effects therefore include chamber variation. The intervals use 20,000 resamples of whole models, preserving each model's three loads. They exclude model-selection bias, controller differences, and uncertainty in real contact properties. One start per condition cannot establish a rare-event rate, consistency across repeat launches, or hardware safety.

[Adapter](match_270101_1603.py) · [First-request runner](panel_270101_1609.py) · [Audit](check_270101_1607.py) · [Preflight](preflight_270101_1603.csv) · [Caplet pilot](pilot_270101_1603.csv) · [Other families](shapes_270101_1603.csv)

The pilot used caplet 12541 with three draws per load and an additional four shapes with one draw per load. The 15 repeated starts matched on controller input fingerprints, first trigger, exit counts, recorded peak values, and launch placement. All six matching archival 12541 first-command results agree on floor placement, optical inputs, trigger time, and local exits. Both available trajectory hashes for the main draw match. An early adapter called the wrong controller library for the 2 millisecond stop delay. The runner now asserts the exact library used by the historical controller. All main rows were regenerated after the correction.

In a scratch copy of the full simulator, keep the directory layout, restored guide sources, and prebuilt macOS MuJoCo controllers. Run from the capture directory with assertions enabled. Existing ledgers are protected by exclusive creation. Start with only the scripts in a fresh copy of this subdirectory. Use the adapter with arguments `preflight`, `pilot`, and `shapes` in separate processes. Then run the first-request runner, the audit, and [this note generator](note_270101_1610.py) with no arguments. The adapter accepts the parked variant through `profile=d.park75`, smoke-tested on three loads of 12541. All tabulated drum launches use the moving version.
"""
if __name__=='__main__':
    result=build()
    with (ROOT/'comparison_270101_1610.md').open('x')as f:f.write(result)

