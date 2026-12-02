# TASK-024: registered HERO height versus original GT

User-authorized scope: all groups, HERO registration only; no new head/body fit or stalk generation. User amendment: use P99 when there is a jump between P99 and the maximum. Figures are English-only.

## Result

- 39 acquisition groups; 65 nonredundant configurations after removing the 28 single-video duplicates represented by 14 qualified JOINT configurations. These are not 39 proven independent specimens: the GT exports contain 25 distinct mesh hashes.
- Replayed 1,153 frozen trusted HERO sources. 50 configurations / 35 groups have measurable heights; 15 configurations / 4 groups have no HERO. All 39 groups have original GT heights.
- 5 group results use historically reliable bases; 30 use weak bases and are diagnostic. Base quality is inherited, not upgraded by this task.
- One configuration triggers P99 replacement: IIa 4.5 mm / R10 / JOINT: maximum 3.231761 mm, P99 0.484237 mm, GT 1.000000 mm; final signed error -0.515763 mm.
- Across all 35 available group results (including weak-base diagnostics), MAE = 0.981621 mm, median absolute error = 0.800077 mm, RMSE = 1.248158 mm, mean signed error = -0.832597 mm, MAPE = 19.069%.
- The 5 historically supported-base groups have MAE 0.629085 mm. This small selected subset is not a full-cohort accuracy claim.

## Measurement and registration contract

1. Reuse the exact frozen M4 video-to-common rigid transforms and BASE-FIRST-003 per-source axial depth bias via `alignment003.source_mesh` and `observations_revision.transform_samples`. Apply each rigid transform once; retain all trusted original face IDs. This is replay of existing full-source registration, not new pairwise optimization or the TASK-021 two-HERO-only representation. Rejected cross-video relations remain rejected.
2. Reuse each configuration's original oriented background base plane. For every vertex referenced by trusted faces, compute h = (n dot V + d) / ||n||. Unreferenced raw vertices are excluded. No mesh closing, body translation, clipping, base-to-head shift, or new surface fitting is performed.
3. Raw maximum is max(h). P99 uses NumPy linear percentile over these source-specific trusted vertices. Overlapping sources remain distinct observations; this percentile is vertex-density weighted, not surface-area weighted. This convention matches the P99 diagnostic shown to the user.
4. For the user-requested amendment, sort heights above P99, prepend P99, and find the largest adjacent gap. If it exceeds 0.3 mm, final height is P99; otherwise final height is the raw maximum. The 0.3 mm engineering threshold uses the existing local-background distance scale; it is not a calibrated statistical test. A large max-minus-P99 difference alone does not trigger replacement. IIa 22/R5 has a 1.106 mm total tail range but only a 0.011 mm largest empty interval, and keeps its maximum.
5. The same rule applies to every configuration. Each group reports the largest final height among its available configurations and records which one supplied it. This scalar aggregation does not assert a 3D alignment between unqualified videos. Both 65-configuration and 39-group tables are retained. Missing results stay unavailable, not zero.
6. GT height is max(Z)-min(Z) of the original Blender evaluated-world mesh, converted by the original METRIC unit scale. GT is not moved to the HERO bottom, rotated to improve height, or resized to nominal diameter. DXY frozen39 identity corrections (legacy Ip2.9 -> Ip2.8; legacy Is6.5 -> IIa6.5) are preserved. This is scalar height comparison, not a new GT pose registration.
7. Error = final HERO height - GT height; relative error = error / GT height * 100. Absolute error is separately retained.

## Freeze, evidence and limitations

All raw HERO heights were frozen before this task loaded GT geometry for comparison. The user requested the P99 amendment after viewing the first results; this is explicitly a post-review method revision, not a fresh blind test. Selection code reads frozen HERO heights only and never uses GT values. The 0.3 mm threshold is applied uniformly without case-specific adjustment. The original maximum-only outputs remain in `audit_raw_max/` and original `run/*/MEASUREMENT.json` receipts remain immutable.

The registration lineage includes the historical 002 calibration inherited by 003; no claim is made that all historical calibration was independent of body hypotheses. This task itself performs no body update. All historical trusted HERO observations are used, including sources outside later TASK-021 FIT-only capture subsets. This is an all-observation descriptive measurement, not a new FIT/holdout regression.

The IIa 4.5 tail has an actual 2.518 mm empty interval, with 67 source vertices above it. Using P99 removes that isolated height excursion but does not fix its weak base or incomplete surface: the final height still underestimates GT by 0.516 mm. All 15 measurable Ip groups underestimate full GT height, by 1.724 mm on average; this remains after the single IIa amendment. HERO coverage and base placement remain important limitations. Dense continuous spikes can survive the jump rule, and a sparsely sampled genuine tip could trigger it; neither issue is resolved by this heuristic.

## Deliverables and reproduction

- [Local gallery](index.html): all groups, all 50 measurable configuration figures.
- [Group comparison plot](GROUP_HEIGHT_COMPARISON.png) and [agreement plot](HEIGHT_AGREEMENT.png).
- [39-group table](GROUP_HEIGHT_COMPARISON.csv), [65-configuration table](CONFIGURATION_HEIGHT_COMPARISON.csv).
- `HEIGHT_POLICY.json`, `SELECTED_HEIGHTS.json`, `HEIGHT_SELECTION_FREEZE.json`, `PREDICTION_FREEZE.json`, `GT_HEIGHTS.json`, `VERIFICATION.json`.
- Full registered open meshes and original source/face/vertex IDs are local in `run/<group>__<configuration>/REGISTERED_HERO.npz`. Large meshes are not uploaded. Source receipts and measurement receipts are retained.
- `bash experiments/TASK-024-REGISTERED-HERO-HEIGHT/reproduce.sh` from this worktree; requires the frozen historical workspace assets and the pinned environment.

Figures show real HERO triangles (subsampled for plotting only), base coordinates in mm, the final measurement segment, and original GT scalar height. The P99 segment is placed on an interpolated trusted triangle edge at that level. A rejected raw maximum remains marked. No synthetic GT overlay is presented as a scene alignment.

## Verification

Six analytic tests cover trusted-vertex filtering, plane normalization, rigid invariance, invalid planes, disconnected versus continuous tails, and repeated/permuted samples. Independent verification recomputes 50 raw extrema, all 50 P99 decisions, each original maximum vertex directly from its raw mesh/rigid transform/axial bias, 39 GT heights, group aggregation and errors. Source hash and original face identity checks are retained.

## Per-group results

| Group | Config | Final mm | Raw max mm | P99 mm | GT mm | Error mm | Error % | Method / base |
|---|---|---:|---:|---:|---:|---:|---:|---|
| IIa 14.0 mm / R10 | JOINT | 1.743 | 1.743 | 1.657 | 1.600 | 0.143 | 8.916 | MAX_NO_TAIL_JUMP / SUPPORTED_BASE |
| IIa 14.0 mm / R5 | JOINT | 2.057 | 2.057 | 1.790 | 1.600 | 0.457 | 28.573 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 22.0 mm / R10 | 006 | 4.603 | 4.603 | 4.367 | 4.400 | 0.203 | 4.614 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 22.0 mm / R5 | 005 | 5.015 | 5.015 | 3.909 | 4.400 | 0.615 | 13.968 | MAX_NO_TAIL_JUMP / SUPPORTED_BASE |
| IIa 4.5 mm / R10 | JOINT | 0.484 | 3.232 | 0.484 | 1.000 | -0.516 | -51.576 | P99_AFTER_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 5.2 mm / R10 | 001 | 0.794 | 0.794 | 0.689 | 1.100 | -0.306 | -27.861 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 9.5 mm / R10 | JOINT | 1.437 | 1.437 | 1.313 | 1.900 | -0.463 | -24.394 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 9.5 mm / R5 | 004 | 1.817 | 1.817 | 1.693 | 1.900 | -0.083 | -4.364 | MAX_NO_TAIL_JUMP / SUPPORTED_BASE |
| Ip 10.3 mm / R5 | JOINT | 10.842 | 10.842 | 10.412 | 12.714 | -1.872 | -14.723 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 12.0 mm / R10 | 005 | 13.657 | 13.657 | 13.168 | 16.100 | -2.443 | -15.173 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 12.0 mm / R5 | 005 | 13.484 | 13.484 | 13.077 | 16.100 | -2.616 | -16.250 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 2.8 mm / R10 | JOINT | 1.906 | 1.906 | 1.776 | 3.050 | -1.144 | -37.496 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 2.8 mm / R5 | NONE | N/A | N/A | N/A | 3.050 | N/A | N/A | NOT_EVALUABLE / NOT_EVALUABLE_NO_HERO |
| Ip 20.0 mm / R10 | 005 | 28.383 | 28.383 | 27.970 | 31.181 | -2.797 | -8.971 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 4.0 mm / R10 | 004 | 2.582 | 2.582 | 2.327 | 4.366 | -1.784 | -40.862 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 4.0 mm / R5 | JOINT_005_006 | 2.308 | 2.308 | 2.136 | 4.366 | -2.058 | -47.137 | MAX_NO_TAIL_JUMP / SUPPORTED_BASE |
| Ip 4.7 mm / R5 | NONE | N/A | N/A | N/A | 7.074 | N/A | N/A | NOT_EVALUABLE / NOT_EVALUABLE_NO_HERO |
| Ip 5.6 mm / R10 | 005 | 6.056 | 6.056 | 5.772 | 7.413 | -1.357 | -18.307 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 6.2 mm / R10 | 004 | 6.487 | 6.487 | 6.302 | 7.900 | -1.413 | -17.885 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 6.2 mm / R5 | JOINT | 5.729 | 5.729 | 5.341 | 7.900 | -2.171 | -27.484 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 6.4 mm / R10 | JOINT | 6.769 | 6.769 | 6.530 | 7.843 | -1.075 | -13.702 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 7.1 mm / R10 | 005 | 8.403 | 8.403 | 8.205 | 9.134 | -0.731 | -7.999 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 8.8 mm / R10 | JOINT | 8.863 | 8.863 | 8.599 | 10.237 | -1.373 | -13.415 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 8.8 mm / R5 | 005 | 8.813 | 8.813 | 8.567 | 10.237 | -1.423 | -13.904 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Ip 9.7 mm / R5 | 004 | 10.242 | 10.242 | 9.724 | 11.843 | -1.601 | -13.519 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 10.5 mm / R10 | 005 | 3.298 | 3.298 | 3.039 | 3.698 | -0.400 | -10.819 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 10.5 mm / R5 | NONE | N/A | N/A | N/A | 3.698 | N/A | N/A | NOT_EVALUABLE / NOT_EVALUABLE_NO_HERO |
| Is 14.0 mm / R10 | NONE | N/A | N/A | N/A | 4.718 | N/A | N/A | NOT_EVALUABLE / NOT_EVALUABLE_NO_HERO |
| Is 14.0 mm / R5 | 004 | 5.519 | 5.519 | 5.138 | 4.718 | 0.802 | 16.994 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 18.0 mm / R10 | 005 | 7.033 | 7.033 | 6.898 | 6.987 | 0.047 | 0.667 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 18.0 mm / R5 | 005 | 7.329 | 7.329 | 6.813 | 6.987 | 0.342 | 4.898 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 4.8 mm / R10 | 004 | 1.302 | 1.302 | 1.130 | 1.800 | -0.498 | -27.664 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 4.8 mm / R5 | JOINT | 1.386 | 1.386 | 0.950 | 1.800 | -0.414 | -22.977 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| IIa 6.5 mm / R10 | JOINT | 1.269 | 1.269 | 1.130 | 1.430 | -0.161 | -11.292 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 7.0 mm / R5 | 004 | 2.122 | 2.122 | 1.794 | 2.340 | -0.218 | -9.336 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 7 mm / R10 | JOINT | 1.387 | 1.387 | 1.216 | 2.340 | -0.953 | -40.732 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 8.8 mm / R10 | 005 | 2.720 | 2.720 | 2.540 | 3.520 | -0.800 | -22.729 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
| Is 8.8 mm / R5 | 004 | 3.273 | 3.273 | 3.138 | 3.520 | -0.247 | -7.026 | MAX_NO_TAIL_JUMP / SUPPORTED_BASE |
| Is 9.79 mm / R10 | JOINT | 3.090 | 3.090 | 2.911 | 3.920 | -0.830 | -21.174 | MAX_NO_TAIL_JUMP / WEAK_BASE_DIAGNOSTIC |
