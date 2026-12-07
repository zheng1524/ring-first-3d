# TASK-AB-RING-SIFT-PARITY-003

User-approved correction, 2026-12-07: apart from necessary camera differences use the frozen mainline processing; Ring reads frozen outputs; SIFT reruns HERO to produce independent geometry. Prior 002 results remain unchanged. Base commit 19482fed2d489ebaa104447feffffcd5015ff345.

## Composition before implementation

| Stage | Existing implementation | Classification | Boundary and verification |
|---|---|---|---|
| sample and pose inventory | 002 frozen PAIRS/GRAPHS/SOURCES/PAIR_POSES and raw SIFT arrays | REUSE | hash all input manifests and raw graphs, retain all2698 pairs |
| Ring geometry | M4 consume.load_source, original R1 trusted selection | REUSE | no 001 oldcase axial-correction branch; no new Ring inference |
| HERO | original run_mvs005_supported.main + run_mvs_adapter3.load_official | ADAPT IO only | same original four ordered images/masks/K and weights/options; only c2w differs; no Ring depth input |
| mesh | original v6_common.depth_mesh after original linear352→360 mapping | REUSE | replay frozen Ring tuple, compare mesh topology and mapping |
| cleaning | R1 snapshot surface_clean.mapped_input_for_source + classify_native(mapped_input=...) | ADAPT paths | original CAD, thresholds, trusted F[state==0], source identity retained |
| metric frame | 001 metric_scale, original single A-side baseline | REUSE | one scalar + one A-camera gauge transform for entire graph; no B correction/ICP |
| projection | original frozen renderer project/render/score | REUSE | restore original CAD first-hit rule; same fixed CAD geometry in common A coordinates, never attach CAD using SIFT B pose |
| sensitivity | 002 project(cad=False) | REUSE | noCAD reported separately, not mislabeled as mainline |
| display | original dense_background/figure | ADAPT metadata | SIFT background from newly inferred SIFT depth, fixed world CAD, identical image/layout rules |
| ranking/report | 002 difference.compare and aggregation concepts | ADAPT | full denominator, all failures/empty supports, old-vs-new and independent B |

## Approved scope and boundaries

Keep all original A/B/source-frame identities; do not reselect supports to rescue failed SIFT parents. Source eligibility requires all original four SIFT cameras to pass the unchanged held geometry gate. Ring frozen source selection remains unchanged. The baseline is the historical R1 snapshot 29874fe61f59c429fb83d2377ab707c847992ef8, not older same-name workspace modules. M4 geometry is placed once using its frozen rigid transform.

SIFT camera gauge uses the fixed A Ring camera only to express the entire already-scaled solution in the native Ring coordinate system required by the mainline CAD cleaner; no independent per-video or per-source rigid fitting. Cross-video target CAD uses the frozen M4 transform, shared between both arms, and is explicitly a common geometric prior, not an independent pose estimate.

## Execution

- [x] Freeze inherited identities and SIFT four-camera jobs before new inference.
- [x] Write failing boundary tests for own-depth provenance, fixed CAD placement, proper scale/gauge and unsupported parent rejection.
- [x] Reproduce original HERO/mesh/clean pipeline on a frozen Ring tuple as an adapter smoke check; production Ring remains read-only.
- [x] Run all eligible SIFT jobs and retain failures; no alternate supports or fallback Ring depth.
- [x] Render every eligible original pair with own trusted source, original CAD visibility, and paired noCAD sensitivity.
- [x] Recompute rankings, cohort denominators, maximum original six-panel figures and registration evidence.
- [x] Independent review, full numerical audit, tests and Chinese report.
- [x] Explicit stage/commit/push independent branch and verify remote SHA/files.

Scripts live in this task code/, outputs in metrics/, figures/, local_results/. Large raw outputs remain local. Shared source modules and old workspaces remain read-only. No GT is used; camera scale and frozen CAD are conditional priors.
