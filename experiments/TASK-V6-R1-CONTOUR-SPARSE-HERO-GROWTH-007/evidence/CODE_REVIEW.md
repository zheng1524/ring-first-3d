# Independent review — 007 before full prediction batch

Reviewed commit `c9f0a99be420a550bc31069ca033b44908f00197` and the completed IIa4.5 first run. Reviewer did not edit prediction code or read GT geometry/GT manifests.

## Corrected before the first run

1. Resized camera K now follows pixel-center scaling `(c+0.5)*scale-0.5` in the explicit contour renderer and differentiable mask renderer. The raw R1 contract is RGB 640×360 / native HERO 640×352; treating native K as RGB K would be wrong.
2. Full raw-HERO P0/final reporting now reuses the same P0 missing penalties. Whole-source conflicts remain in the complete diagnostic denominator; they are not an automatic Body veto.
3. Sparse-anchor acceptance now rejects increased missing-anchor count as well as increased fixed-domain cost. Selected rows and weights are immutable; missing rows remain in the score.

## Checked

- 8 physical groups / 11 explicit main configurations, including prior severe-CAD failure; no implicit switch to easier local configurations. Original nine configurations use bit-identical 003/005/006 P0 V/F/F_solid/b.
- Selection uses raw native depth, unchanged b003, original mask and per-video CAD. Sources touching current HOLDOUT Target/Support are excluded. Multi-view consistency and direction strata use FIT observations. Body distance is not a hard exclusion; region labels are explicitly geometric height proxies.
- Anchor weights normalize within source and video, with a shared-parent degree discount. Unselected candidates and reasons remain recorded. The IIa4.5 smoke result has 48/48 valid anchors throughout; its neck proxy has zero selected anchors and is marked missing.
- Axial target is `D_raw-b003`; camera/world transformations preserve native axial ray convention. No camera, scale, Ring, bias or GT optimizer variable was introduced.
- Explicit visible-contour correspondences and axial intersections are rebuilt at each optimizer step. Native mask and actual triangulated CAD queries are reused.
- Growth uses the historical cubic BSplineSweep with learned tail controls and two elliptical axes, a multi-face disk replacement and shared original rim IDs. Old material triangles retain explicit provenance. The older 006 short single-triangle extrusion is not called.
- New material faces cannot inherit old Ring penetration allowance. Unchanged material triangles compare against the stricter P0/current probe ceiling; reverse CAD samples, topology, self-intersection, base and per-FIT-image Ring checks remain active.
- Body is saved and hashed before post-fit HERO fields. The post-fit residual is never used for Body acceptance. Raw observations are not rewritten. Held sources remain unchanged by the reused 006 field fitter.
- Controls use the same P0 and optimizer budget, with sparse depth disabled in the loss and in seed evidence. They still record raw-anchor diagnostics without gating on them.

## Reporting and remaining verification requirements

- “Contour-led” describes projected-shape constraints and acceptance gates, not a measured gradient dominance claim. IIa4.5 step-zero loss terms are mask≈0.024365, explicit contour≈0.000286, weighted sparse depth≈0.054892. Do not claim that contour gradients dominate solely from coefficient choices.
- The numerical missing penalty is a fixed finite cost. Missing counts and per-anchor identity should be retained; a complete-loss decrease alone is not proof that every individual anchor improved.
- `key007()` currently covers new task modules/config/cases/kernel manifest. Final freeze must additionally hash actual reused 005/006 module paths plus historical `body_update.py`, `lengths.py`, and their imported scientific dependencies. This review does not replace final import-origin/hash verification.
- If Sweep raises midway through optimization, the current exception path does not persist partial step history and reports no completed optimizer block. Such failed partial steps must be marked `NOT_RECORDED`, not asserted to be zero actual work, unless partial logging is added before those runs.
- Historical G01/G03 Boolean code was inspected; this run uses the shared-rim 002 topology backend. Do not claim execution of the embedded Boolean route. Root anatomy remains unverified even if mesh gates accept a protrusion.
- Open3D intersection checks exclude shared-vertex triangle pairs; CAD area/depth are quadrature/probe estimates, not a continuous collision proof. Original cap semantics still preclude anatomical volume/3D-IoU claims.
- 003 may already incorporate views designated as current007 HOLDOUT. The current split isolates007 fitting only, not the entire upstream reconstruction.

No additional finding requires stopping the completed IIa4.5 run. Full-batch outcomes, freeze receipts, GT separation and final claims still require post-run verification.
