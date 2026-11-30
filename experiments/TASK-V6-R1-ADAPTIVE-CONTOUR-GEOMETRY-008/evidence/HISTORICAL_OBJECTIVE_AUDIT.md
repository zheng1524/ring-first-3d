# Historical objective composition audit

No GT files or metrics are read by `objective008.py`. Audit precedes scientific optimization. User-specified001/002 historical reference is238c2da1cd842c0eba710a4ec44db5f437bff8e4. The parent fetched this exact object before scientific runs. Both001 body_update.py and002 projection_gate.py are byte-identical to the protected runtime lineage copies (SHA256 table below), resolving the initial object-availability gap. Actual runtime uses these protected copies, snapshotted in5b36aba0c51d09e5d9403cad6c80bed251e15424.013 original git object is also readable.

| Actual source | Path | SHA256 |
|---|---|---|
| Protected lineage | `src/ring_first_3d/mainline/lineage/experiments/TASK-E4-MULTIVIEW-STRUCTURAL-UPDATE-001/code/body_update.py` | `ea4e97b8e335c664cc1a95a03dc9532133784a0e6008896676511fd4ab388752` |
| Protected lineage | `src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/projection_gate.py` | `3df496781754172f5833a6157a94384113fc09c5ba5980d00da83d3d07af68e3` |
| 013 db14df2627ab903925d18eb4f7c26bf85c3844d0 | `experiments/TASK-E4-PYTORCH3D-RING-AWARE-001/runs/FREE_VERTEX_013/code/contour_objective.py` | `09fb65ff2016f558673eabfd2aa842731d1f4b7e8b96ea761ffd9e1d65c31aa8` |

001 `projection_jacobian` is compiled verbatim from its protected lineage source as a single AST function, avoiding CLI imports. Per-view derivative and stacked Jacobian least-squares residual tests are adapted to current frames. No two-video requirement: independent directions suffice. No type/ID/Ring-name predicate enters the objective.

002 `ProjectionGate.rebuild` runs unchanged on native masks and frozen native K/c2w with each video's transformed CAD. It supplies fresh body/CAD visibility, bidirectional pairs, face/bary identity, exact mutuality, normals and unknown Ring masks. The adapter retains normal + SDF Huber terms. Accepted pairs use a fixed512-slot budget per direction; unused/rejected slots each cost0.5, retaining absent correspondence mass. Candidate/accepted/rejection counts are reported. All FIT remain; optical-axis density discounts balance directions within each video; videos have equal total weight. IDs only associate frames.

013 positive foreground-miss and negative known-background quadratic regions are reused with fixed observed-pixel denominators.005 supplies the repaired PyTorch3D native pixel-center raster and true axial-Z interpolation. Input K remains frozen; resized K uses `(pixel + 0.5) * scale - 0.5`. CAD occlusion has the same0.05mm margin/0.03mm sigmoid in train/evaluate. Contours remain in native pixels at both resolutions. Region derivatives use192 longest-side; candidate acceptance repeats the same formula at native resolution.

007 `sparse_axial_loss` / `anchor_statistics` are imported without rewriting. Rows contain frozen raw axial depth,003 bias, rays and weights. Assignments use true ray intersection excluding inferred base and CAD-hidden hits. Missing anchors have the same nearest-triangle surrogate in training and scalar acceptance. Separate `anchor_statistics.complete_loss` remains a diagnostic, not an alternative scalar objective. Increased missing-anchor count is rejected. No source offset is optimized.

## Candidate contract

`refresh(V)` rebuilds native correspondences/anchors. `loss(Vtensor)` differentiates frozen assignments. `evaluate(V,native=...)` refreshes the candidate and computes the same scalar, mutating its assignment cache. Search restores/refreshes accepted assignments before derivative or cheap surrogate evaluation, then evaluates fresh correspondences before acceptance. Snapshot/restore methods supply this transactional cache boundary.

`accept(new,old,initial)` compares objective to current accepted state. Relative to P0: reliable views(IoU>=0.8) allow <=0.01 IoU decrease /1nativepixel boundary MAE increase; all FIT allow <=0.03 /3pixels. Overall objective cannot increase. Bounds are shared across all cases. HOLDOUT is reported, never used for loss/acceptance.005 P/Q is not a competing gate.

`consensus(V)` returns every FIT derivative,R+/R- counts,world-to-pixel Jacobians and signed target-minus-projection residuals. Contour support uses >=2view gradients with agreement>=0.5, or >=2Jacobian supports with singular ratio>=0.02 and residual<=0.6; both require >=10degree participating-camera span. Base-cap vertices are pinned. Search008 filters proposed derivatives by this mask; allFIT remain in acceptance. NO_CONSENSUS disables filtering. Axial gradients have an independent depth-consensus mask: selected anchors require >=2 independent raw-depth confirmations, zero depth contradictions and a current valid noncap axial triangle hit.007 confirmation already excludes parent overlap>=0.5 and angles<5degrees. These supported triangle vertices may receive axial gradients even outside contour support; unsupported contour gradients remain suppressed. `filtered_vertex_gradient` adds the two separately filtered fields. NO_ANCHORS disables depth gradient, depth mask and missing-anchor gate. Unreferenced retained old vertex IDs are pinned.

## Checks

Nine tests cover signed region gradients, unknown exclusion, pixel-center scaling, identity-renaming invariance, consistent/opposed Jacobian residuals, both explicit contour directions including missing mass, and P0 acceptance permitting small frame fluctuations. `OBJECTIVE_IDENTITY_CHECK.json` records actual P0 calibration: same-resolution loss/evaluate match exactly, native score uses identical terms, FITweight sum1, nonzero gradients. These numerical tests do not establish reconstruction success.

Pre-run depth check (`DEPTH_CONSENSUS_CHECK.json`): IIa5.2/004 has48 eligible raw anchors,69 depth-supported vertices including37 outside contour support; NO_ANCHORS has0 depth-supported vertices. This is an interface/gradient check, not an accepted geometry or GT result.
