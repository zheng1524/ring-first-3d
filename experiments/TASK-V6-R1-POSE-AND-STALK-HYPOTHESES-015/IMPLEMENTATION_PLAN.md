# TASK-015 Implementation Plan

Current model, single agent, explicitly approved by user. Use executing-plans inline; no subagents. Base d01bed13954c3ba69d65e5f0386a5b978638d761. New search and audit adapters are explicitly authorized by TASK_SPEC; no upstream changes.

## Composition and design
| Stage | Existing implementation | Action | Verification |
|---|---|---|---|
| Inputs | context014.source, regions014.prepare; 002 consume_revision / 003 consume003 | ADAPT output boundary only | all 11 exact SOURCE hashes and original FIT |
| Geometry audit | 002 raw R1 cameras/CAD, 003 transformations | ADAPT independent matrix reconstruction | center/full rotation/normal/size/projection and finite differences |
| Observation registration | frozen R1 Ring observations and 002 registration records | REUSE measurements, ADAPT audit | distinguish numerical agreement from independent support |
| Hypothesis search | 013 growth.candidate / EmbeddedSweep / exact union | ADAPT root/axis/length generation, no visible-root admission gate | side/back/hidden roots and bounded scale coverage |
| Body baseline | 008 Chart and 014 saved candidates | REUSE same P1 geometry | same current FIT/Q/physical gates |
| HERO | 007 trusted anchors, 012 candidate_overlap/source guards | ADAPT common native observations and first-hit comparison | disappearance cannot improve score; record independent sources |
| Acceptance | 008 Domain/Acceptance, 013 physical, 014 triangle FCL | REUSE; replace all-directions-positive condition with visibility semantics | retain Q, FIT, Ring/base/mesh/FCL |
| Postfreeze | post013 evaluation, 014 boundary audit | ADAPT output and paired comparison | 150 identity-matched frames, shape-only GT |
| Figures | 013/014 local original-image plotting | ADAPT two requested figures | real frames, Chinese annotations, mm |

Bounded ray-depth endpoint proposals and spatially diverse connected surface roots are preferred over local visible-root perturbation or an unbounded optimizer. Proposal depth range derives from P1 extent; the anecdotal 3 mm shift is not a parameter. Coarse all-FIT silhouette compatibility applies before shortlist. All successfully generated coarse meshes receive both contour and HERO ranking. Missing coverage is explicit; candidate may not improve by losing fixed observation coverage. Do not require a hidden stalk to fill an outline. Limited independent evidence gives conditional geometry and direction uncertainty, not anatomy.

## Execution
- [x] Inspect and smoke-test reused entrypoints; write failing boundary tests for transform conventions, occlusion classification, balanced fixed-denominator depth ranking and root diversity.
- [x] Implement context015.py and pose015.py; compare raw R1 chain against actual inputs for all configurations; test reversible small displacement in two real views. Audit independent observed Ring arcs / existing non-symmetric registration evidence and retain uncertainty.
- [x] Reproduce Ip10.3 two fixed native windows exactly before introducing new hypotheses.
- [x] Implement hypotheses015.py and hero015.py using existing real sweep/union and quality guards. Record all proposal exclusions, old baselines and new geometry; run index 2 first then identical full-cohort budget.
- [x] Implement accept015.py; shortlist distinct candidates after whole-cohort coarse run; perform full native FIT/Q/physical/FCL gates, write one P2 or exact P1 per config. No independent patch combination.
- [x] Freeze predictions/code/import hashes before evaluation. Preserve errors and NOT_EVALUABLE. **Deviation:** legacy loader preloaded HOLDOUT arrays before freeze; strict read-after-freeze was not met. Disclose in HOLDOUT_IO_AUDIT, add strict replay wrapper, verify numerical input equality across all 11 configurations.
- [x] Implement post015.py; use existing evaluation on paired original frames and common evaluable boundaries, include 014 comparison and Ip10.3 local results. Produce exactly two Chinese figures and TECHNICAL_REPORT.md.
- [x] Verify frozen hashes, input identity, 11/8 denominators, exact fallbacks, first-hit/coverage receipts, tests and two figures; prepare explicit curated delivery. Git commit/push and remote SHA verification are recorded in the final handoff after artifact freezing.

No unrequested gallery, HTML, videos or per-case figures. Source identity statistics only. No GT tuning, camera optimization or mainline promotion. Frozen upstream assets remain read-only.
