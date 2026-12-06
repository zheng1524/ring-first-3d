# TASK-AB-RING-HERO-001 execution plan

**Authorization:** User explicitly requested execution of `provenance/PM_TASK.md`. Its frozen scientific design, minimal SIFT adapter, isolated branch, commits and delivery are the authorized scope. No change to case selection or scientific mainline.

**Goal:** Five-pair historical replay, same-input Ring/SIFT camera controls, and fixed-camera depth controls with auditable failures.

**Architecture:** Import the frozen renderer at a105ccc36 and its unchanged projection, scoring and six-panel functions. Keep all new adapters, outputs and runtime caches here. Source caches, DXY and original workspace remain read-only.

**Tech stack:** Existing Python environment, NumPy, OpenCV, Open3D, SciPy, Matplotlib. No model inference if cached inputs verify.

## Composition before implementation

| Stage | Existing route / entrypoint | Inputs → outputs | Status | Verification |
|---|---|---|---|---|
| Frozen input loading | a105ccc36 `render_frozen_pairs.prepare/source_surface/frame_for` | selected/pool/mesh/images → exact A/B | REUSE | digest, camera, vertex RGB assertions |
| Historical prediction | frozen `project`, `reprojection.render` | original trusted A + B camera/CAD → uncut support | REUSE | self A/A, B/B and historical counts |
| Scoring | `reprojection.evaluate` | prediction + B RGB/Mask → counts/MAE | REUSE | arithmetic + Mask permutation |
| Six panels | frozen `figure/dense_background` | prediction and scores → PNG | ADAPT arguments/title only | exact historical figures/counts |
| RGB features/matching | `mainline.native.rgb.features/mutual` | original RGB + synthetic zero labels → SIFT | REUSE | no Ring/Mask/pose supplied |
| 1A | OpenCV `findHomography/remap` + plane pose boundary | same A support/texture → two warps | ADAPT authorized by PM | homography vs ray/plane equality |
| 1B | original frame/candidate inventory + RGB primitives | same graph → unscaled poses; one A scale | ADAPT / clean multi-view boundary gap explicitly authorized by PM | cheirality, reprojection, connectivity, no target-mask choice |
| Experiment 2 | frozen project/render, ray/plane depth adapter | same A rays/faces/colors → three depths | ADAPT authorized by PM | A support equality, invalid counts, shared-support comparison |
| Cross-video visualization | original LOCAL sources + each method's transform | same sources → same-view/section plots | ADAPT | inverse COMMON transform history and source hashes |
| Report | new task-specific tables | all five cases, NA included → Chinese report | ADAPT | denominator and paired pixel audit |

The existing registry is present but has no single frozen-five-pair composition. This task records the actual a105ccc36 reproduction and pins the R1 execution 29874fe61, M4 80d00ad35 and DXY publication e42c759c. A task route entry will be added after verification. No older candidate route is promoted to scientific success.

## Execution checklist

- [x] Isolate sparse shared-object clone at `/home/liu/ring_first_3d_ab_ring_hero_001`, start a105ccc36, branch exp/AB-RING-HERO-001. Original checkout untouched.
- [x] Read task, pinned publication README/ASSETS and renderer; confirm all frozen asset paths exist; import frozen kernel with redirected runtime cache.
- [x] Freeze hashes, frames, source face/vertex IDs, K/poses, CAD and config before comparisons.
- [x] Replay all five historical pairs, save predictions, figures, self checks and historical/new numerical comparison.
- [x] Write adapter tests, observe missing implementation failure, implement geometry/warp adapter, verify numerical equality and invalid geometry handling.
- [x] Run 1A fixed SIFT homography and Ring homography through identical inverse mapping.
- [x] Run experiment 2, record equally weighted A-pixel median offset, A support checks, common-A and common-B scores, mask permutation hashes.
- [x] Trace and solve 1B all frozen localization inputs. Save unscaled graph, gates, components, scale anchors and all failures. Render fixed A surface using relative poses without target CAD.
- [x] Plot Is48 local sources and identical sections without transform leakage; independent point metric NA if no verified held-out annotation.
- [x] Review full task against artifacts, run tests and numerical audit, prepare Chinese technical report and preview index.
- [x] Explicit stage lists only; commit small deliverables, incremental push, verify remote branch SHA. See provenance/DELIVERY.json.

## Fixed validation commands

`bash experiments/TASK-AB-RING-HERO-001/run.sh test`

`bash experiments/TASK-AB-RING-HERO-001/run.sh all`

`bash experiments/TASK-AB-RING-HERO-001/run.sh audit`

Tests must establish plane/H equivalence below 1e-7 pixel, reject non-positive intersections, preserve identity warp support, and leave predictions invariant under scoring-mask permutation. Historical integer counts must match exactly, with float comparison at 1e-10. Failures remain rows and never become zero error.
