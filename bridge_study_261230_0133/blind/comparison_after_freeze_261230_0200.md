# Common benchmark after independent design freeze

Keep this file out of the initial design session. Release it to both designers once each has saved an unmodified design, cassette selection rule, control schedule, simulator, and initial report. Run the frozen versions first. Any redesign prompted by these tests belongs in a separate comparison.

## Inputs to share

Use one profile per bottle. Dimensions are length × width × thickness in millimeters. Mass is the whole piece in grams. For hard capsules use a cylinder with hemispherical ends, with the stated length including both ends. Share the same meshes where possible. The effective friction, face curvature, shell joints, softness, and manufacturing variation are uncertain.

| Profile | Shape | Dimensions (mm) | Mass (g) | Basis |
|---|---|---|---:|---|
| A1 | Hard capsule | 21.49 × 7.44 × 7.44 | 0.49675 | Supplement sample A1 |
| F1 | Hard capsule | 21.69 × 7.49 × 7.49 | 0.60196 | Supplement sample F1 |
| H1 | Hard capsule | 21.22 × 7.47 × 7.47 | 0.63480 | Supplement sample H1 |
| I1 | Hard capsule | 23.06 × 8.34 × 8.34 | 0.75014 | Supplement sample I1 |
| J1 | Hard capsule | 23.31 × 8.35 × 8.35 | 0.71970 | Supplement sample J1 |
| 00 | Hard capsule | 23.40 × 8.56 × 8.56 | 0.800 | Agreed model proxy |
| Short capsule | Hard capsule | 18 × 6 × 6 | 0.280 | [Prazaxa 75 mg](https://www.kegg.jp/medicus-bin/japic_med_product?id=00059342-002) |
| Round | Round tablet | 7.1 × 7.1 × 3.2 | 0.130 | [Forxiga 5 mg](https://www.kegg.jp/medicus-bin/japic_med_product?id=00062726) |
| Diamond | Diamond tablet | 10.9 × 7.9 × 4.0 | 0.260 | [Forxiga 10 mg](https://www.kegg.jp/medicus-bin/japic_med_product?id=00062726) |
| Thin | Elongated tablet | 8.1 × 4.1 × 2.4 | 0.100 | [Zetia EZ10](https://www.kegg.jp/medicus-bin/japic_med_product?id=00052867) |
| Small softgel | Oval softgel | 9.5 × 6.3 × 6.3 | 0.250 | [Nifedipine Sawai 5 mg](https://www.kegg.jp/medicus-bin/japic_med_product?id=00055658-001) |
| Large vitamin | Elongated tablet | 19 × 8 × 6 | 0.950 | Generic model proxy |
| Fish oil | Oval softgel | 25 × 8.5 × 8.5 | 1.320 | Generic model proxy |

The first five rows use gross mass and mean dimensions from [Evaluation of Physicochemical Properties of Beetroot-Based Dietary Supplements, Tables 1–3](https://www.mdpi.com/2304-8158/10/8/1693). The linked Japanese product records give nominal dimensions in section 3.2. For the short capsule and small softgel, assume a circular transverse section. The proxy rows are engineering inputs. They do not certify a particular brand or size standard.

## Comparison plan

1. **Apply the frozen selection rule.** Record the drum, guide, adapter, and control setting per row. Count distinct physical variants, including adjustments that require new prints. Mark unsupported cases explicitly. Report the six long capsules separately from the seven additional shapes. A convenience panel cannot measure market coverage.
2. **Use matched packs.** For the six long profiles, a reference block uses eight starts each, seeds 7101–7108, and two consecutive one-piece requests. For direct replay, exchange a neutral file of initial poses and velocities relative to a shared bottle outlet, with bottle dimensions, gravity, units, and quaternion convention. The reference starts from 16 randomly placed pieces before gravity settling and retains those in the bottle. Record the actual retained count. Equal seed numbers alone do not produce identical packs across implementations. Where packs cannot be matched, label the comparison unpaired.
3. **Check generalization.** The reference block has already been used for development. Use fresh packs for the independent test. One option is seeds 95301–95308, after confirming neither team used them. Apply the same two-request test to the additional shapes. Keep a separate stress block for high and low fill, ten successive requests where stock allows, varied friction and tolerances, and a finer time step. Separate sensor retries from first attempts. State which blocks actually ran.
4. **Measure delivery.** Count distinct pieces exiting through the intended outlet, checked against a downstream collection region. Flag late, partial, or off-path exits. Allow a fixed observation interval after motion ends and report its length. Score a clean attempt when motion completes, exactly one piece arrives, and no pinch flag occurs. Record zero, multiple, stall, timeout, control veto, and numerical failure separately. Record counts after recovery as a second outcome. Never silently discard failed starts.
5. **Use consistent warning definitions.** For rotary drives, a comparison stall is less than 2° forward progress in 200 ms while at or above 90% of the torque limit for at least 90% of that window. Exclude intentional pauses. A pinch flag is simultaneous opposing normal contact loads on one piece from two distinct bodies, including a moving mechanism, each at least 0.5 N and separated by more than 120° for at least 10 ms. Sum loads by body as vectors and sample at least every millisecond. Report native safety stops as well. These thresholds are diagnostic conventions. They do not establish physical damage.
6. **Inspect handoff.** Immediately before closure, record full seating, the angle to the shaft for each of the four lowest capsule centers in height order, and contact with the next piece. A queued pair has a seated first capsule and an immediately adjacent second capsule over the same channel, both within 15° of the shaft. For a vertical stack, check center spacing of 0.75–1.25 diameters vertically. Count longer contiguous queues separately. For nonvertical feeds, report distance along the actual feed path separately. Body identities are for analysis only.

## Return the comparison

For each design and profile, report both requests clean per original start, first request clean per start, and clean, empty, multiple, stopped, and flagged counts per attempted turn. A first-turn stop prevents a two-clean success and creates no imaginary second attempt. Show paired gains and losses, uncertainty by initial pack, and how many unique parts each design needed. Include per-turn data and traces of disagreements. Distinguish reproducibility across engines from validation against a physical prototype.
