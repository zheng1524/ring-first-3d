# 006 small alternating and added-stalk pilot

Base: 40f1f5511dfab897533b1fd71134032793c04f32. User-authorized follow-up; 005 is read-only. Task ID assigned locally: TASK-V6-R1-HERO-BODY-ALTERNATING-006.

| Capability | Existing entry | Action | Verification |
|---|---|---|---|
| Frozen inputs, camera/Ring/HERO identity | 005 context005.load / 003 consumer | REUSE | hashes and 005 tests |
| Real Body optimizer | 005 Domain.optimize; historical graph + SmoothARAP | ADAPT through subclass, no copied optimizer | native axial Z and accepted displacement |
| Body-guided HERO alignment | 005 correspondences; 003 source mesh | ADAPT A1 to B1 face hits; regularized local axial field | moved B1 changes target; bounded field, held unchanged |
| Added connected stalk | historical 018 only has fixed-topology chart | user-authorized new topology adapter, reuse optimizer/guards | connected new faces, no duplicate hidden shell, original IDs retained |
| CAD gates / severe screen | 005 run005 and guards005 | REUSE; no severe-conflict rescue | retained failures + per-video gates |
| GT and gallery | 005 gt_shape005 and gallery005 | ADAPT only input/state boundary | freeze before GT; real images 3/video |

Registry exists; docs/architecture.md absent. This is an experimental composition, not promotion to mainline.

## Fixed experiment choices before results
- Same six physical entities and nine main configurations as 005. Start from exact 005 P0 (official003), not a hidden intermediate. B1 is recomputed with unchanged 005 optimizer.
- Compare full route to same-start no-A1/no-added-topology 005-compatible route on verified IIa4.5 and Ip10.3. 005 remains historical reference for all entities.
- A1: use B1 visible material triangle axial intersections, FIT-only source mask, no background or camera change. First bounded scalar ±.05 mm; if residual remains >.1 mm, regularized smooth radial basis axial patch, bound .2 mm additional, no per-source scale. Preserve raw D and record exact offset for every original sample; export mapped full local mesh.
- Body update after A1 uses same graph and Adam. Evaluate both original measurements and aligned measurements on fixed domain. Acceptance cannot use GT/HOLDOUT; raw-data drift and all geometry gates retained. Record HERO displacement separately from Body.
- Ip10.3 and Ip12: infer candidate region/direction from FIT foreground residuals and available HERO, add connected material triangles by replacing a selected triangle with a tapered extrusion sharing its boundary. Topology seed and joint optimization both saved. Retry a rejected seed with revised evidence/shorter extension and constrained original-vertex motion, never lower Ring gates. Unknown back geometry labelled inferred candidate, not verified stalk.
- Geometry acceptance remains 005 CAD per-video, base, self intersection, degeneracy, front occlusion, fixed FIT observations. Severe Is004 fails directly.
- Freeze all predictions/config/source before reading original Blender GT. Reuse scale1 independent rigid scoring, full GT denominator, cap semantics NOT_EVALUABLE. Known 005 GT scores may not tune this run.
- Reuse existing HTML; 3 frames/video, P0/final Body, HERO before/after; actual-triangle stalk sections for Ip cases. Retain every rejected candidate on disk and in audit tables.

## Execution
- [ ] Baseline tests and input/005 hash protection.
- [ ] Regression tests for B1 dependence, local patch field, held exclusion, connected added topology.
- [ ] Implement thin A1 and topology adapters; run one flat and Ip example, diagnose/retry without GT.
- [ ] Run six entities and same-start controls, record actual steps/acceptance/all failures.
- [ ] Freeze; independent GT scoring; concise reused gallery/report.
- [ ] Independent review, tests, explicit commit/push and remote verification.

## Observation-driven retry fixed before GT access
Ip10.3 and both Ip12 configurations accepted a connected seed, but the full shared-Body graph proposal worsened original-face or reverse CAD containment. Preserve parent P2/RESULT/COMPLETE unchanged. `refine006.py` performs 12 Adam steps with the original vertex prefix pinned and 64 graph nodes, evaluating all five alphas [1,.5,.25,.125,.0625]. It retains the same initial/current gates and missing-domain penalties. This tests added-vertex freedom separately; it is not a successful global joint update. Every candidate and parent SHA is retained. FINAL_INPUTS selects accepted REFINE_ACCEPTED if available, otherwise original P2; freeze covers both histories. No Blender geometry or current-run GT scoring was accessed before this decision.
