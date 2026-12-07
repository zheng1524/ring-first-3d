# TASK-AB-RING-SIFT-EXPAND-002 implementation plan

User authorization: execute the supplied PM task and first locate/reuse the mature A→B display source. The task specifies the scientific design and permits only batch manifests, path adapters, summaries and display assembly. Starting SHA c982d8e9289c86f63c8cdb2c922ff4e64666f68b; isolated clone `/home/liu/ring_first_3d_ab_ring_sift_expand_002`, branch `exp/AB-RING-SIFT-EXPAND-002`.

## Composition inventory before code

| Stage | Existing source | Interface / reuse | Validation |
|---|---|---|---|
| 39 group identities / trusted sources | R1 FULL_MANIFEST; M4 GROUP_INDEX and status tables, `consume.load_source` | REUSE indexed source and camera identities, ADAPT batch inventory | 39 groups, 27 common + 8 single + 4 none; hash all consumed inputs |
| Frozen original five shapes | 001 `run.load_case`, frozen renderer `prepare` | REUSE exact source/camera/texture; A-local conversion only | original 1B per-pixel and 2/5 success regression |
| RGB-only multi-view | 001 `sift_pose.matching/training_seed/reconstruct/diagnostics` | REUSE unchanged function/config; ADAPT graph/path and pair scale boundary | same seed, frame/edge order, training split and 60 BA budget |
| A-side conditional metric scale | 001 `metric_scale` | REUSE one graph-wide factor; per-B fixed anchors excluding B | unscaled retained; no B pose used |
| Foreground render/evaluation | frozen `reprojection.render/evaluate`; 001 `project(cad=False)` | REUSE both arms without target CAD | store prediction before evaluation; mask-independent ranking |
| Mature full-scene display | `TASK-AB-FROZEN-HERO-REPROJECTION-001/code/render_frozen_pairs.py::dense_background/figure` | REUSE full native depth grid, original 6-panel layout/color limits; ADAPT local metadata and title/explicit CAD display reference | both methods project own A background; raw arrays identical to rankings |
| Difference ranking | task-specified D_image formula | ADAPT numerical output reducer, no target inputs | synthetic overlap/exclusive/empty support tests |
| Registration sections | 001 local-coordinate/`trimesh.intersections.mesh_plane` approach | ADAPT batch selected source packages, same coordinates and bounds | no repeated COMMON transform; metric consistency only |

No existing mainline stage is reimplemented. The new D_image reducer and deterministic A/target batch inventory are explicitly requested task interfaces. Existing route registry will receive one conditional-experiment composition entry after verification.

## Ordered execution

- [x] Locate original dense background and six-panel source; inspect paths and side effects; isolate clone.
- [x] Freeze config, full 39-group inventory, source selection and every directed pair before any expanded SIFT or projection ranking.
- [x] Run original five pair regression: 2 metric successes, 3 exact failure reasons, all numeric pixel counts, shape disagreement references.
- [x] Run each frozen single-video / cross-video graph once with unchanged 001 solver and retain all failed stages.
- [x] Project every preregistered eligible pair through unchanged foreground renderer, calculate true-B scores separately from prediction-vs-prediction D_image.
- [x] Aggregate pair, video, acquisition group and physical-design identities separately; include groups without A/surfaces.
- [x] Rank all joint successes and required subsets; render both full six-panel images for overall and independent-B maxima using reused native background and figure functions.
- [x] Rank cross-video groups, generate up to three same-local-surface registration overlays/sections; no replacement for failures.
- [x] Audit all denominators, freezes, code hashes, masks, summary calculations and display sources; independent review; Chinese technical report and figure index.
- [x] Explicitly stage small artifacts, commit/push the independent branch and verify remote SHA. Original workspaces/caches/DXY remain read-only.

## Runtime boundaries

Existing Python `/home/liu/polyp_research/ring_anchor_3d/.venv/bin/python`; PYTHONDONTWRITEBYTECODE=1; MPLCONFIGDIR/TMPDIR/test cache exclusively in this task. Disk initially ~3.1 GiB free. Stream renders and retain compact foreground RGBA/support for joint successes; only selected diagnostic figures and small summaries enter Git. Preserve all numerical rows; no per-case tuning or selection based on outcomes.
