# 007 Implementation / frozen experiment protocol
User authorization: TASK_V6_R1_CONTOUR_SPARSE_HERO_GROWTH_007.md; direct implementation requested.
Base e9a5cbb8ecdfe035424e541ca5420bb49da994fa. 005/006 are read-only controls. No updated Body hot start.
Goal: FIT contour-led shared Body optimization with preselected raw axial anchors, genuine spline sweep growth, then post-Body-freeze HERO alignment.
Architecture: thin adapters around frozen003 loader, 005 visibility/graph objective, 002 B-spline, historical embedded sweep/Boolean, 006 bounded alignment and existing shape evaluator/gallery.
Tech: CPU PyTorch/PyTorch3D, Open3D, SciPy, Blender exact Boolean when needed.

## Composition before implementation
| Stage | Existing entrypoint | Adaptation | Verification |
|---|---|---|---|
| R1→003/P0 | context005.load / consume003.load_configuration | hash-verified eight physical groups from 003 index | same-start V/F/b equality |
| FIT masks/visible contour | objective005.Domain; historical002 optimizer | recast every optimization step; fixed cameras and P/Q | synthetic projection, no held fitting |
| Sparse raw depth | original sources via context005.load | NEW authorized selection adapter: FIT-only, CAD visibility, local/cross-view consistency and stratified limited votes | selection invariance to Body shift; no held selection |
| Body | deformation_graph.py / smooth_arap.py @238c2da1 | contour loss plus sparse axial constraints, unchanged b003 | gradients, gates, real displacement |
| Stalk | bspline_sweep.BSplineSweep @238c2da1; embedded_sweep/union_mesh @bac3fc89 + documented engineering fixes | FIT evidence seeds, trainable centerline and both axes; shared-rim first, embedded Boolean available | new connected faces, differentiable axes, actual intersections |
| Gates | guards005 / guard006 | fixed per-video CAD and image checks; raw whole-HERO diagnostics never veto by themselves | failure receipts |
| Post-freeze HERO | alignment006 | call only after Body accepted/frozen, keep raw/aligned | Body hash unchanged |
| GT / gallery | gt_shape005, gallery005/006 | post-freeze identity audit, same-scale rigid/fixedP0 scores and actual sections | no GT prediction dependency |

## Protocol fixed before scientific runs
- Keep original six cases; add two from 003 inventory by available inputs/morphology (no GT selection). Freeze CASES before runs, no dropped failures.
- Hold all camera/CAD/base/bias and FIT/HOLDOUT identities. Source whose target/support intersects held frames is ineligible for anchors.
- At most 48 anchors/configuration, at most 4/source; strata by video, optical direction and geometric height/normal proxy. Region names are geometric proxies, not verified anatomy.
- Raw axial D preserved; corrected physical depth D-b003. Reject nonfinite/negative, real CAD occlusion, nonforeground/background/base, locally inconsistent and independently contradicted depth. Body proximity only soft weight, never exclusion.
- 3 blocks × 12 Adam steps, graph32; fresh contour/axial correspondences each step; contour weights as005, sparse anchor weight .12 (sigma .2mm). Bound total old-Body displacement 1.2mm, base vertices pinned.
- Sweep five cubic controls, elliptical axes,16 stations/16 angles; fit observed foreground residual support; up to two seeds and12 Adam steps each. No anatomy-derived length targets or GT. If evidence insufficient retain NO_IDENTIFIABLE_STALK.
- Same 005 numeric CAD/severe/base/self-intersection gates; new faces cannot add CAD penetration. FIT IoU decrease max .003, PQ increase max .5px; selected-anchor fixed-domain cost nonworsening and complete contour+anchor objective improves. Missing full HERO is diagnostic, not veto.
- Candidate alphas [1,.5,.25,.125,.0625]. All evaluated candidates and failures retained. No tuning after GT access.
- Ip10.3/Ip12 additionally contour-only same-start controls, identical budget with sparse anchor weight zero; seed evidence may use raw depths only in main, controls use FIT contour and initial depth proxy explicitly.
- Body frozen per configuration before HERO bounded field fit (006 .2mm), no subsequent Body changes.
- Freeze all predictions/config/code/input identity before reading GT geometry. Evaluate all cases, NO_VERIFIED_3D_GT remains in denominator.
- Shape evaluator same 006 scale1 SE3,24 starts,6000 samples,60 iterations; fixedP0 diagnostic, mean/P95/coverage/Fscore. No cap volume/IoU claim.
- Existing simple gallery; final GT overlay/triangle section/local detail and IIa4.5 bottom-alignment sensitivity; only few image projections.

## Execution
- [ ] Verify inputs / baseline / protect005006; commit CASES/config.
- [ ] Test sparse anchor selector and spline adapter, implement contour-led runner.
- [ ] Execute all selected configurations and paired contour controls; save accepted/rejected states.
- [ ] Freeze Body then bounded HERO alignment; freeze predictions.
- [ ] Verify GT identities, evaluate, extend existing gallery and independent code review.
- [ ] Report, explicit add/commit/push, verify remote SHA and links.

## Pre-run interface review clarification (no scientific prediction yet)
- Sparse objective directly calls historical002 ProjectionGate.loss (weight .5,192px longestside) plus005 native PyTorch3D mask; original005 P/Q is retained for full-resolution evaluation/gating. The loss and gate are intentionally different residual forms.
- Both resized raster/contour intrinsics use pixel-center (c+.5)*scale-.5, verified against R1 metadata; frozen005/006 unchanged.
- Missing sparse-anchor count cannot increase; fixed missing cost robust(20) plus this count gate. Missed anchor optimization uses nearest actual triangle surrogate, reports real ray intersection separately.
- Shared-rim B-spline is first choice; it directly preserves a multi-face disk boundary, no Boolean needed if connection is valid. Five cubic controls,16×16surface;6mm length/3mm semiaxis safety bounds, no desired length. Whole HERO missing penalty frozen to P0 for before-after diagnostics.
