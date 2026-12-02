# TASK-024: base-normal HERO point-height distribution

## Current user-authorized method

Latest instruction: analyze the point-cloud height distribution along the base normal and exclude small populations severely separated from the rest. This supersedes the previous P99 fallback. No registration, head, body, or stalk fitting is rerun. English-only figures are retained.

The point cloud consists of vertices referenced by frozen trusted HERO faces in the shared metric coordinate system. For normalized base plane (n,d), each point has signed height h = n dot V + d. The base remains at height zero; the final measurement is the maximum retained signed height, not the range between the cloud minimum and maximum.

Uniform exclusion rule (GT is not an input):

1. Sort the full height distribution and split it at adjacent gaps greater than 0.3 mm.
2. Components containing at most 1% of all points are possible sparse outliers.
3. Exclude them only if their combined population is also at most 1% and a larger population remains. Otherwise preserve all points and record the reason.
4. Compute final height and descriptive distribution statistics from the retained points. P99 remains diagnostic and is never substituted for the final value.
5. Keep original HERO geometry unchanged. Save excluded registered vertex IDs, original vertex IDs, source IDs and signed heights in `run/*/EXCLUDED_HEIGHT_POINTS.npz`.

The 0.3 mm distance scale is carried over from the preceding rule; the 1% cap makes the user's "few points" condition explicit. These are common engineering thresholds, not a calibrated statistical test. The same rule applies to every case, including multiple substantial separated components. No GT score chooses thresholds or exclusions.

## Results

39 acquisition groups / 65 configurations / 1,153 frozen trusted HERO sources. Four groups (15 configurations) lack HERO and remain unavailable; 35 groups (50 configurations) are measurable. Original GT heights are available for all 39 groups. There are 25 unique GT mesh hashes, so 39 acquisition groups are not 39 established independent specimens.

Exactly 3 configurations contain excluded sparse components, totaling 94 points. Only one final height changes from the original maximum.

| Configuration | Excluded / original points | Excluded % | Raw max mm | Final mm | GT mm |
|---|---:|---:|---:|---:|---:|
| GP_IIa_4.5mm_closed_R10_single_refY__JOINT | 67 / 74668 | 0.08973 | 3.231761 | 0.584875 | 1.000000 |
| GP_Ip_20.0mm_closed_R10_single_refY__005 | 10 / 552782 | 0.00181 | 28.383281 | 28.383281 | 31.180536 |
| GP_Ip_8.8mm_closed_R5_single_refY__004 | 17 / 204302 | 0.00832 | 8.515361 | 8.515361 | 10.236608 |

IIa 4.5/R10 has 67 isolated upper points spanning 3.103–3.232 mm, separated from the remaining 74,601 points by 2.518 mm. Removing those points leaves a true retained maximum of 0.584875 mm (previous P99 fallback: 0.484237 mm); GT is 1.000000 mm. The new signed error is -0.415125 mm.

Ip20/005 loses 7 isolated low points and 3 isolated intermediate-height points. Both substantial components remain: the lower component contains 23,119 points and the upper component 529,653. Ip8.8/R5/004 loses 17 isolated low points. Their maximum heights do not change. Ip20/004 and Ip6.2/R10/005 have separated but substantial components; none of those points are excluded.

- All 35 available group results, including weak-base diagnostics: MAE 0.978746 mm, median absolute error 0.800077 mm, RMSE 1.247085 mm, mean signed error -0.829721 mm, MAPE 18.781%.
- Five group results have historically reliable bases; 30 have weak bases. Supported-base subset MAE remains 0.629085 mm. Do not treat the weak-base results as validated height accuracy.

## Registration, GT and denominator contract

Frozen M4 rigid transforms and BASE-FIRST-003 `alignment003.source_mesh` axial corrections are replayed, retaining all trusted original face identities. No rejected cross-video relation is introduced. Fourteen qualified JOINT configurations replace their 28 duplicate single-video configurations. Unqualified single-video configurations remain separate. Group results use the largest final height among available configurations, with the contributing configuration named; this scalar aggregation does not assert a 3D merge.

Original Blender evaluated-world coordinates are converted using the original METRIC units, and GT height is max(Z)-min(Z). GT is not translated to the cloud minimum, rotated to match measured height or resized to nominal diameter. DXY identity corrections (Ip2.9 -> Ip2.8; Is6.5 -> IIa6.5) are preserved. Signed error is final HERO height minus GT height, and relative error is signed error / GT height * 100.

Original registration calibration includes historical 002 body-related calibration inherited by 003; this task does not claim a body-independent historical lineage. It performs no new body update. All historical trusted HERO sources are measured, including sources outside later FIT-only captures; this is descriptive all-observation evaluation, not a new held-out regression. Raw measurements were frozen before this task's first GT comparison. Both subsequent statistical changes were user-requested after review and are disclosed as post-review revisions.

## Distribution limitations

The distribution is over source-specific trusted vertices. No resampling, overlap deduplication, area weighting, or independence weighting is introduced, so sampling density and repeated evidence affect population counts. The rule is deliberately conservative: a continuous spike can remain, while a genuine isolated sparse tip could be excluded. Height-only isolation does not establish semantic or anatomical invalidity. Base uncertainty and missing HERO surface coverage are not repaired by filtering. The filtered measurement remains relative to the same base plane.

## Delivery and verification

- [Local gallery](index.html): English point-height distributions, retained/excluded populations, actual HERO elevation and scalar GT comparisons.
- [Group comparison](GROUP_HEIGHT_COMPARISON.png), [agreement plot](HEIGHT_AGREEMENT.png), [39-group CSV](GROUP_HEIGHT_COMPARISON.csv), [65-configuration CSV](CONFIGURATION_HEIGHT_COMPARISON.csv).
- `SELECTED_HEIGHTS.json` contains component ranges, populations, removal decisions, retained quantiles/mean/std, highest retained vertex and receipt hashes.
- `HEIGHT_POLICY.json`, `HEIGHT_SELECTION_FREEZE.json`, `PREDICTION_FREEZE.json`, `GT_HEIGHTS.json`, `VERIFICATION.json` provide method and provenance records.
- `audit_raw_max/` and `audit_p99/` preserve superseded results. Original registered meshes and source receipts stay immutable; exclusion IDs affect only statistics.
- Reproduce with `bash experiments/TASK-024-REGISTERED-HERO-HEIGHT/reproduce.sh`; frozen local historical assets and the pinned environment are required.

Eight analytic tests cover trusted-face vertex use, plane normalization, rigid invariance, invalid planes, sparse detached high/low/intermediate clouds, substantial separated components, continuous tips and the total-removal cap. Independent verification checks all 50 full distributions and excluded-ID receipts, original raw extrema, final retained vertices, 39 GT heights, aggregation and errors. The 52 PNGs are checked with a local gallery link audit.

## Per-group final comparison

| Group | Config | Final mm | Raw max mm | P99 reference mm | GT mm | Error mm | Error % | Excluded points | Base |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| IIa 14.0 mm / R10 | JOINT | 1.743 | 1.743 | 1.657 | 1.600 | 0.143 | 8.916 | 0 | SUPPORTED_BASE |
| IIa 14.0 mm / R5 | JOINT | 2.057 | 2.057 | 1.790 | 1.600 | 0.457 | 28.573 | 0 | WEAK_BASE_DIAGNOSTIC |
| IIa 22.0 mm / R10 | 006 | 4.603 | 4.603 | 4.367 | 4.400 | 0.203 | 4.614 | 0 | WEAK_BASE_DIAGNOSTIC |
| IIa 22.0 mm / R5 | 005 | 5.015 | 5.015 | 3.909 | 4.400 | 0.615 | 13.968 | 0 | SUPPORTED_BASE |
| IIa 4.5 mm / R10 | JOINT | 0.585 | 3.232 | 0.484 | 1.000 | -0.415 | -41.512 | 67 | WEAK_BASE_DIAGNOSTIC |
| IIa 5.2 mm / R10 | 001 | 0.794 | 0.794 | 0.689 | 1.100 | -0.306 | -27.861 | 0 | WEAK_BASE_DIAGNOSTIC |
| IIa 9.5 mm / R10 | JOINT | 1.437 | 1.437 | 1.313 | 1.900 | -0.463 | -24.394 | 0 | WEAK_BASE_DIAGNOSTIC |
| IIa 9.5 mm / R5 | 004 | 1.817 | 1.817 | 1.693 | 1.900 | -0.083 | -4.364 | 0 | SUPPORTED_BASE |
| Ip 10.3 mm / R5 | JOINT | 10.842 | 10.842 | 10.412 | 12.714 | -1.872 | -14.723 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 12.0 mm / R10 | 005 | 13.657 | 13.657 | 13.168 | 16.100 | -2.443 | -15.173 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 12.0 mm / R5 | 005 | 13.484 | 13.484 | 13.077 | 16.100 | -2.616 | -16.250 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 2.8 mm / R10 | JOINT | 1.906 | 1.906 | 1.776 | 3.050 | -1.144 | -37.496 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 2.8 mm / R5 | NONE | N/A | N/A | N/A | 3.050 | N/A | N/A | 0 | NOT_EVALUABLE_NO_HERO |
| Ip 20.0 mm / R10 | 005 | 28.383 | 28.383 | 27.970 | 31.181 | -2.797 | -8.971 | 10 | WEAK_BASE_DIAGNOSTIC |
| Ip 4.0 mm / R10 | 004 | 2.582 | 2.582 | 2.327 | 4.366 | -1.784 | -40.862 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 4.0 mm / R5 | JOINT_005_006 | 2.308 | 2.308 | 2.136 | 4.366 | -2.058 | -47.137 | 0 | SUPPORTED_BASE |
| Ip 4.7 mm / R5 | NONE | N/A | N/A | N/A | 7.074 | N/A | N/A | 0 | NOT_EVALUABLE_NO_HERO |
| Ip 5.6 mm / R10 | 005 | 6.056 | 6.056 | 5.772 | 7.413 | -1.357 | -18.307 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 6.2 mm / R10 | 004 | 6.487 | 6.487 | 6.302 | 7.900 | -1.413 | -17.885 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 6.2 mm / R5 | JOINT | 5.729 | 5.729 | 5.341 | 7.900 | -2.171 | -27.484 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 6.4 mm / R10 | JOINT | 6.769 | 6.769 | 6.530 | 7.843 | -1.075 | -13.702 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 7.1 mm / R10 | 005 | 8.403 | 8.403 | 8.205 | 9.134 | -0.731 | -7.999 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 8.8 mm / R10 | JOINT | 8.863 | 8.863 | 8.599 | 10.237 | -1.373 | -13.415 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 8.8 mm / R5 | 005 | 8.813 | 8.813 | 8.567 | 10.237 | -1.423 | -13.904 | 0 | WEAK_BASE_DIAGNOSTIC |
| Ip 9.7 mm / R5 | 004 | 10.242 | 10.242 | 9.724 | 11.843 | -1.601 | -13.519 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 10.5 mm / R10 | 005 | 3.298 | 3.298 | 3.039 | 3.698 | -0.400 | -10.819 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 10.5 mm / R5 | NONE | N/A | N/A | N/A | 3.698 | N/A | N/A | 0 | NOT_EVALUABLE_NO_HERO |
| Is 14.0 mm / R10 | NONE | N/A | N/A | N/A | 4.718 | N/A | N/A | 0 | NOT_EVALUABLE_NO_HERO |
| Is 14.0 mm / R5 | 004 | 5.519 | 5.519 | 5.138 | 4.718 | 0.802 | 16.994 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 18.0 mm / R10 | 005 | 7.033 | 7.033 | 6.898 | 6.987 | 0.047 | 0.667 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 18.0 mm / R5 | 005 | 7.329 | 7.329 | 6.813 | 6.987 | 0.342 | 4.898 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 4.8 mm / R10 | 004 | 1.302 | 1.302 | 1.130 | 1.800 | -0.498 | -27.664 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 4.8 mm / R5 | JOINT | 1.386 | 1.386 | 0.950 | 1.800 | -0.414 | -22.977 | 0 | WEAK_BASE_DIAGNOSTIC |
| IIa 6.5 mm / R10 | JOINT | 1.269 | 1.269 | 1.130 | 1.430 | -0.161 | -11.292 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 7.0 mm / R5 | 004 | 2.122 | 2.122 | 1.794 | 2.340 | -0.218 | -9.336 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 7 mm / R10 | JOINT | 1.387 | 1.387 | 1.216 | 2.340 | -0.953 | -40.732 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 8.8 mm / R10 | 005 | 2.720 | 2.720 | 2.540 | 3.520 | -0.800 | -22.729 | 0 | WEAK_BASE_DIAGNOSTIC |
| Is 8.8 mm / R5 | 004 | 3.273 | 3.273 | 3.138 | 3.520 | -0.247 | -7.026 | 0 | SUPPORTED_BASE |
| Is 9.79 mm / R10 | JOINT | 3.090 | 3.090 | 2.911 | 3.920 | -0.830 | -21.174 | 0 | WEAK_BASE_DIAGNOSTIC |
