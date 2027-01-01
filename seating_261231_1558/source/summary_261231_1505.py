"""Compact engineering summary of all completed batches. Read-only with respect to the solver."""
from expanded_261231_1453 import *
from collections import Counter
from itertools import chain
import re
def link(pattern,title):
    found=sorted(ROOT.glob(pattern))
    assert found,pattern
    return f'[{title}]({found[-1].relative_to(ROOT)})'
def table(headers,rows):
    line=lambda r:'| '+' | '.join(map(str,r))+' |'
    return '\n'.join([line(headers),line(['---']+['---:']*(len(headers)-1))]+[line(r)for r in rows])
def named(a):
    names={SLIM:'Original, synced',PHASE[-1]:'Five, aligned and alternating',START:'Five, half pitch',SIDE:'Side shelf',NARROW:'Tapered V',WIDE:'No shelf, circular motion',chosen():'Five, tuned pulse',QUARTER:'Eight, quarter pitch'}
    if a in names:return names[a]
    if a.startswith('hp_'):return a[3:].replace('_',' ').replace('straight','Standard').replace('lifted','Raised').replace('sync','together').replace('alt','alternating')
    s=SAWS[a]
    label={'saw':'original saw','reverse':'reversed saw','late':'late peak','crown':'rounded crest'}[s.profile]
    return f'{s.n} teeth, {label}, {s.height:g} mm relief'
def card(sets_by_design):
    return table(['Configuration','Clean','Singles only','Strict','Clean and ≤7','Warning','Stop','Empty turns'],
        [[named(n)]+[q[k] for k in ('passed','raw','strict','metered','press','stop','miss')]for n,q in
         sorted(((n,tally_group(g))for n,g in sets_by_design.items()),key=lambda u:-u[1]['passed'])])
def pairs_label(first,second):
    v=paired(first,second,'passed')
    return f"{v['up']} gained, {v['down']} lost"
def score(tag):
    return sets(rows(tag))
def brief():
    # Separate the prospectively selected comparison from the subsequent screens.
    full=score('fresh')
    extra=score('spacing')
    check=sets(nominal())
    hopper=score('hoppercheck')
    from combine_261231_1459 import COMBO
    assert COMBO[0]==QUARTER
    follow=sets(ensure('combined',COMBO[1:],MATCHED,12.5,8))
    follow[QUARTER]=check[QUARTER]
    compare_rows=[]
    for i,key in enumerate(COMBO):
        row=tally_group(follow[key])
        assert row['starts']==24
        compare_rows.append(['Reversed' if i%2 else 'Original','49 mm' if i>=2 else '45 mm']+[row[k] for k in ('passed','strict','metered','press','stop','miss')])
    assert set(full)==set(nominees()) and len(extra)==4 and len(hopper)==4
    assert len(check)==10
    core=chosen()
    def passed(a):return sum(r['passed']for r in check[a])
    assert paired(full[SLIM],full[core],'passed')['up']==21
    ledger=next((ROOT/'diagnosis').glob('ledger_2*.csv'))
    assert len(list(csv.DictReader(ledger.open())))==28

    from reversal_261231_1503 import compare, interruptions
    summary=compare()
    stops=interruptions()
    flips=[r for r in stops if r['batch']=='combined']
    assert len(flips)==7 and all(r['seat']=='-1' and float(r['overlip'])>0 for r in flips)
    bystep=[[a['arm'],*[x[k] for x in (a,b) for k in ('passed','stop','press')],a['changed_with_step']]
           for a,b in zip(summary[::2],summary[1::2])]
    pitches=[float(r['pitch']) for r in flips]
    assert sum(r['multi'] for r in summary)==0
    finer=[r for r in stops if r['batch']=='refined' and r['arm']=='Reversed throughout']
    assert len(finer)==6 and all(r['seat']=='-1' and float(r['overlip'])>0 for r in finer)
    assert [r['passed'] for r in summary[1::2]]==[13,13,6,9]
    assert all(a['passed']==b for a,b in zip(summary[::2],[14,12,9,7]))
    s=['# One capsule at a time',
       ' · '.join([link('showcase/one*mp4','Watch the 59-second film'),link('loaded_video/reversal_2*mp4','Watch the reversal'),link('video_gallery*html','Eight videos'),link('analysis/geometry/tooth_comparison*pdf','Tooth dimensions'),link('analysis/geometry/hopper_reference*pdf','Hopper dimensions'),link('diagnosis/ledger*csv','All 28 failures')]),
       '**The two rows can walk a capsule uphill in the simulation. No design has established physical reliability.** The quarter-pitch offset is worth testing against aligned teeth. Reversing the slope helped isolated capsules on average, but the outcome depended on pitch and the pile above the stairs.',
       '## What stopped the original 28 runs?',
       'Out of 48 starts, 20 completed eight clean commands. Ten others delivered eight singles but triggered a feeder warning. Six failed only from a bridge across the shelf, four only from an unseated tip, three only from a drum stall, and one only from a late arrival. Four had mixed failures.',
       'There were 40 empty turns. On 30, the stairs were empty with stock above them. One capsule spanned both wings on 27. A touching pair bridged the other three. On 21 of the 27, the crosswise capsule also contacted the downstream cover during loading. On the remaining 10 empty turns, six tips reached the drum without seating, and four capsules reached the stairs late. Repeated turns can reflect one persistent blockage.',
       'The upper wings were parked throughout every sustained feeder warning. The moving stairs pressed one or two capsules against the underside of the wings on nine warning turns and against the cover on four. Four separate drum stalls started with an empty seat and a tilted capsule or pair at the entrance. Removing duplicate same-point contacts after closure preserved all four simulated stalls. The proposed force threshold has no measured relationship to capsule damage.',
       ' · '.join([link('diagnosis/findings*md','Forces and stall details'),link('starvation/locations*pdf','Three illustrated misses'),link('starvation/notes*md','Empty-turn evidence')]),
       '## What counts as success?',
       'Unless marked otherwise, a run starts with a pile and issues eight commands. **Singles only** means exactly one exit on each completed turn and all eight completed. **Clean** also excludes pending exits and modeled opposing forces of at least 0.5 newtons sustained for 10 milliseconds. **Strict** also requires a matching seated identity and modeled overlap no greater than 0.25 mm. **Clean and ≤7** limits the sampled peak stair inventory to seven. That limit is an engineering target. Warning and stop count affected runs and can overlap. Empty turns counts completed commands without an exit.',
       '## Did pulse tuning improve reliability?',
       'We tested 1, 2, and 4 orbits (about 56, 111, and 222 milliseconds at 18 Hz), peak coupling of 45%, 80%, or 100%, and triggers at one, two, or four capsules or fewer. We screened all 27 combinations in two mechanisms. The nominal signal counts centers on the stair region every 2.5 milliseconds. Pulses have a smooth rise and fall and start at least 280 milliseconds apart. Both wings move in the feed and vertical directions. Their transverse gap stays fixed. There is no separate shaker.',
       'The selected alternative had five teeth per row, a 9.085 mm pitch, 4.5425 mm stagger, opposite rail and wing motion, two cycles, 100% gain, and a trigger of one. In the 48 historical runs it recovered 14 of the 28 original failures but lost seven of the 20 original passes. It was selected on these data, so they cannot establish an improvement.',
       '**72 new 16-capsule piles per design**',
       card(full),
       'The selected version gained 21 and lost 12 versus the original, a difference of +12.5 percentage points. The 95% paired interval ranged from −5.6 to +30.6 points, including no change. The comparison resamples all six capsule profiles together within each of 12 random seeds. Changing just the standard half-pitch pulse from 80% at two to 100% at one reduced empty turns from 33 to 25, but clean runs fell from 35 to 32. No multiple exits were recorded in this group. The 14 Hz circular control also changed the rise and orbit, so the result cannot be attributed to removing the shelf alone.',
       'The mechanism runs an 18 Hz ellipse unless otherwise specified. With angle θ, forward displacement is 2.7 sin θ mm and height change is 1.25 cos(θ − β) mm. At β = 115° the five-tooth stagger fed 21 of 24 isolated launches, versus 0 at β = 33°. At 33° the upper half-stroke moved a tooth 4.53 mm forward, close to a half pitch. The capsule still slipped. Support switching alone did not guarantee forward travel.',
       '## How much should the two rows overlap?',
       'With eight teeth at 5.678 mm pitch, the right row was shifted toward the bottle. Both stair halves moved 180° apart. The same was true of the two pulsed wings. These are **48 separate matched piles**. The quarter pitch gained 16 and lost five compared with aligned teeth. The 95% exploratory paired interval for the difference was +4.2 to +43.8 percentage points. The stagger also changes the heights of the clipped teeth at each end.',
       table(['Stagger','Distance','Clean / 48','Clean and ≤7','Warning','Stop'],[[f'{cases[n].stagger*100:g}%',f'{RUN/8*cases[n].stagger:.2f} mm',*[tally_group(extra[n])[k]for k in ['passed','metered','press','stop']]]for n in sorted(extra,key=lambda k:cases[k].stagger)]),
       ' · '.join([link('analysis/evidence*md','Pulse studies, time steps, and surfaces'),link('analysis/selection*md','Selection criteria'),link('analysis/historical*csv','Recovered and lost runs')]),
       '## Do larger or reversed teeth help?',
       'The broader screen ran 414 settings with 12 isolated starts each at a 25 microsecond time step. These repeated launches cover three large capsule profiles at four orientations. Across 159 matched pairs of settings, reversal increased clean first exits from 639 to 849 out of 1,908. It raised the last full tooth edge by the entire relief. Swapping direction therefore changes the final handoff as well.',
       table(['Teeth','Pitch','Original / 36','Reversed / 36'],[[n,f'{RUN/n:.3f} mm',a,b]for n,a,b in [(2,12,16),(3,6,13),(4,24,28),(5,30,34),(6,34,34),(8,32,32)]]),
       'The balanced comparison above used 2.7, 4.5, and 6.0 mm relief. Selected larger teeth also used 7.2 mm. Across balanced sections, clean singles at 9, 12, 15, 18, and 21 Hz were 3, 24, 59, 204, and 265 out of 432 each. Each command used a fixed time window, so a faster drive gets more cycles to feed. At center gaps of 1.8, 2.8, 4.4, and 5.6 mm, the counts were 93, 87, 112, and 87 out of 216 each. The stair gap differs from the 12 mm shelf opening. On the seven-shape comparison, late and rounded peaks tied at 194/216.',
       '**24 new loaded starts per design**',
       card(check),
       'Reversal was mixed under load. At three teeth and 4.5 mm relief, it went from 8 clean runs to 2. At five teeth and 2.7 mm relief, it went from 5 to 7, with four stops instead of one. The eight-tooth quarter-offset alternative gave 14/24 clean, with eight gains and two losses against the original 8/24. These are small, uncalibrated comparisons.',
       'The full-pile follow-up used six profiles in four seed groups, 23 piles of 16 and one of 15. Each arm started from identical poses within each matched comparison. Original synced means the old shelf with synchronized rows. The other numbered rows use half-pitch stagger and the standard 80% pulse at two, except the quarter-pitch eight and the tuned five. The tuned five uses half-pitch stagger. The three-tooth and two-tooth options were selected after a 17-configuration six-command screen, and the late and rounded five-tooth rows were added after the isolated screen. Treat this as a small exploratory comparison.',
       ' · '.join([link('analysis/matched_factors*csv','Balanced input comparisons'),link('analysis/all_shapes*csv','414 settings'),link('analysis/geometry/reversal_pairs*csv','159 reversal pairs')]),
       '## Does alternating the hopper wings prevent jams?',
       'The hopper-only experiment held the five-tooth staggered stairs fixed and varied 12 hopper shapes, each with synchronized and opposite wings. One wing reached its high point as the other reached its low point in the opposite-motion version. Both wings had separate force measurements in both cases. Every shape used the same 12 starting piles and five commands in the screen. Across 144 starts per motion, empty turns with bare stairs and stock above dropped from 44 to 12. Force warnings increased from 43 to 59 affected starts. Clean sequences fell from 67 to 62.',
       'The raised shelf moved the bottom from 45 to 49 mm, leaving more space over the stairs. It reached 10/12 clean with alternating wings in the first screen. A 15 mm wide synchronized shelf also reached 10/12, but only one of those stayed within the seven-capsule target.',
       '**24 matched starts per design with eight commands**',
       card(hopper),
       'At 45 mm, alternating the wings reduced empty turns from 19 to 10 but increased warning runs from 9 to 15. With the shelf at 49 mm, alternating gave 13 clean runs versus 10 together. Raising the alternating shelf cut warning runs from 15 to 2, while empty turns rose from 10 to 21. The tradeoff depends on how many capsules reach the stairs.',
       'The standard alternating hopper duplicates the standard five-tooth row in the table above. These repeated trajectories serve as a consistency check. The 12-shape screening sample used two seed groups. The number of independent starting piles is small. There is no guarantee that moving the shelf and changing the pitch would retain both benefits.',
       ' · '.join([link('analysis/loaded_shapes*csv','Loaded comparisons'),link('analysis/paired_shapes*csv','Paired changes'),link('analysis/shape_starts*csv','Per-start diagnostics'),link('input/hopper_notes*md','Hopper geometry')]),
       '## Can the eight-tooth design use those changes?',
       'This exploratory test reuses the same 24 layouts. Every version uses 1.42 mm stagger, 5.678 mm pitch, 2.7 mm relief, 18 Hz, and opposite motion on both pairs. The V opening is 12 mm, the stair floor gap is 2.8 mm, and a two-orbit pulse peaks at 80% when the stair count is two or fewer. Height means the underside of each wing at rest. The first row repeats the eight-tooth control above.',
       table(['Teeth','Height','Clean','Strict','Clean and ≤7','Warning','Stop','Empty turns'],compare_rows),
       ' · '.join([link('results/common_2*.csv','Control records'),link('results/combined_2*.csv','Three additional combinations')]),
       '## Does it matter which end is reversed?',
       'The stair rises toward the drum. The original saw descends along each tread and steps up at the next tooth. The reversed saw climbs the tread and steps down. At the transfer end, reversal raises the left inner edge from 26.13 to 28.83 mm. The last tooth on the offset right rail is only a quarter of a pitch long, so its edge falls from 28.155 to 26.805 mm. This changes how the capsule is supported during transfer.',
       'We held the wing height at 45 mm and flipped the first six segments on each rail, the remaining segments, or both. The drum section spans the last 11.36 mm on the left and 12.78 mm on the right. The two hybrid designs switch slopes at the junction. That junction can affect the result too.',
       'Every entry counts runs out of the same 24 starting piles. The two groups of columns use different time steps in the solver. Changed is the number of piles whose clean or failed classification switched between steps. Repeating a pile at a second resolution adds no independent evidence.',
       table(['Tooth pattern','Clean 12.5 µs','Stall','Warning','Clean 5 µs','Stall','Warning','Changed'],bystep),
       f'At 12.5 µs, all seven stalls with both sections reversed occurred with the nose past the lip and no capsule fully seated at closure. The leading capsule was tilted {min(pitches):.1f}° to {max(pitches):.1f}° from horizontal. In the filmed fourth turn, capsules 5 and 6 tilt together while the original pocket takes capsule 6 alone. There were no multiple exits in this comparison. Two tips can enter the pocket without either capsule exiting.',
       'At 5 µs, all six fully reversed stalls again involved an unseated capsule past the lip. Keeping the original slopes beside the drum produced more clean runs and fewer stalls at both resolutions, regardless of the upstream pattern. Reversing just the bottle end tied the original at the finer step. Changing resolution switched the clean or failed outcome for 11 to 13 of 24 starts in each design. These results help choose what to print. A particular simulated jam and the exact rates may not repeat on the bench.',
       ' · '.join([link('analysis/reversal_2*.png','Compare the four cuts'),link('loaded_video/reversal_2*.mp4','Watch turn four'),link('analysis/reversal_totals*csv','Counts by step'),link('analysis/reversal_stalls*csv','Every stall'),link('results/sections*csv','Split runs'),link('results/refined*csv','Finer runs')]),
       '## First bench comparison',
       'I would film an eight-tooth matched pair with aligned and 1.42 mm offset rails, starting with inert capsule-shaped blanks. Keep the hopper and drive the same. Record every command, including misses, double exits, stalls, capsules left half seated, and any visible damage. Compare the observed jam locations, slide speed, rebound, and success counts with the model before trusting the ranking. Testing a real sensor and clutch is a separate step.',
       'The model uses rigid capsules with compliant contacts. On 12 fresh starts, changing the integration time step from 12.5 to 5 microseconds moved the tuned five-tooth result from 6 to 10 clean runs. The split comparison above checks the eight-tooth quarter-offset mechanism separately. Agreement at two step sizes would still leave the contact and material assumptions unverified.\n\nAll estimates are simulated. The six loaded profiles cover only 23.06–23.52 mm lengths and 8.34–8.56 mm diameters. Piles contain at most 16 bodies. The model prescribes the wing and staircase paths and assumes exact inventory sensing. It does not establish performance with retail bottle loads, other shapes, printed tolerances, real surface wear, shell deformation, or physical damage.']
    return '\n\n'.join(s)+'\n'
if __name__=='__main__':
    text=brief()
    links=re.findall(r'\]\(([^)]+)\)',text)
    assert all((ROOT/p).is_file()for p in links)
    fn=ROOT/f'findings_{stamp()}.md'
    with fn.open('x')as out:out.write(text)
    print(fn,len(links))
