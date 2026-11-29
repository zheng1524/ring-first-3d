# 005 focused code review

Reviewed prediction commit `7782f53ea`, the completed prediction logs, and the file-free GT evaluator with synthetic fixtures only. No actual GT mesh, identity/size mapping, or GT result was opened. Prediction code was not changed during this follow-up review.

**Status: the previously reported prediction blockers are closed.**

| Finding | Verified closure |
|---|---|
| JOINT used one anchor CAD for every video | `context005.load` verifies each source INDEX/CAD SHA and applies that video's frozen local-to-common rigid transform. `Domain` chooses CAD by frame/source case for depth, visibility, contour and growth. `run005.geometry`, `gate_all`, `image_ring`, and `screen.video_screen` evaluate each video CAD separately. No combined overlapping-CAD parity mesh is used. Completed INPUTS retain CAD identities and transforms. |
| A1 consumed HOLDOUT-source overlaps | `source005.source_fit_mask` distinguishes native reference indices from raw frame numbers, verifies the observed reference→raw identity, and excludes sources whose reference, raw Target, or any raw Support touches HOLDOUT. A1 filters both endpoints of foreground/background pairs, restricts active parameters, filters its crossview domain, and asserts excluded-source deltas remain zero. |
| Excluded sources still influenced FIT balancing | `source_fit_weights` and `_fit_equations` recompute video/direction/correlation weights on the FIT subset and map back to the fixed full source array. Frame weights are also recomputed on FIT only. All sources remain in evaluation. Upstream P0 dependence on held images is explicitly disclosed rather than claiming a newly independent initialization. |
| Growth counted highly shared parents as independent | P2 requires both the configured direction separation and parent-set Jaccard `< 0.5`, in addition to distinct FIT image directions. The growth ledger records raw Target/Support identities. This is the declared correlation safeguard, not a claim of statistical independence. |
| Accepted alpha=1 proposal displacement was logged as zero | `run005.block` now saves `previous_V` before acceptance and measures the proposal against it. Stage-accepted meshes are saved. |

The route still uses the official 003 consumer, original graph/SmoothARAP kernels with SHA checks, metric camera-axis HERO residuals, a fixed complete observation denominator, FIT-only acceptance, bounded source scalars, fresh candidate correspondence/evaluation, and rollback with rejection reasons. Source offsets and shared-body deformation remain separate blocks. No new blocker was found in those reviewed paths.

At review completion, ten `RESULT.json` files shared prediction key `29e445bf4d2667eefde8b584bd1302a3f1e1f38e5ee138ab87d6159aa7dbaf84`. Accepted updates, `NO_ACCEPTED_UPDATE`, and `REJECT_VIDEO_SEVERE_RING_CAD` all remain in the output. Logs retain rejected blocks: for example the stable joint run rejects B2 and records its accepted P2 separately; the Ip 12.0 configurations retain zero accepted displacement. The same-start 2D control is present. These observations establish traceability, not 3D accuracy.

## GT evaluator check and narrowly scoped fix

The evaluator uses 24 proper rigid initializations, symmetric actual-triangle closest-point ICP, scale fixed to one, bidirectional full supplied surface scores, and a separate optional fixed-P0 transform diagnostic. It labels aligned shape separately from unknown absolute video/Ring pose. Actual GT identities, units, cap semantics and prediction freeze remain caller responsibilities; this review did not inspect actual GT.

One volume-only defect was reproduced before fixing: a watertight box with one face reversed and two intersecting closed spheres were incorrectly returned as `EVALUABLE`. `gt_shape005._volume` now checks consistent winding and Open3D actual nonadjacent triangle intersections for prediction and GT before computing volume/occupancy. Invalid solids return `NOT_EVALUABLE_INVALID_SOLID` with reasons/validity, while surface distances remain available. Existing cap-semantics and open-solid exclusions are retained.

Only `gt_shape005.py` and `test_gt_shape005.py` were changed for this fix; neither is in the prediction scientific key. The evaluator is stable at SHA256 `c1b7d265b575145101810725465f7d4af57bf1e3770562f1e6fb254d92896ddb` and will not be changed by this reviewer after this checkpoint.

Validation: source-review tests **6/6 passed**; GT synthetic tests first reproduced the two invalid-solid failures, then **6/6 passed in 0.988 s**, including known rigid recovery, refusal to fit scale, cap semantics, and the two new volume guards. `git diff --check` passed. No additional research run or real-GT read was performed by this reviewer.
