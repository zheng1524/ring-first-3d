# TASK-024: full HERO point-cloud height along the base normal

## Corrected measurement definition

Latest user correction: include the point-cloud distribution on both sides of the inaccurate base plane. The base now supplies only the measurement direction, not the lower endpoint.

For each point referenced by a trusted HERO face, let h = n dot V + d, where n is the normalized frozen base normal. After the existing sparse-outlier exclusion, the final height is:

**H = max(h retained) - min(h retained) = max(n dot V retained) - min(n dot V retained).**

Negative signed heights participate exactly like positive heights. Points are not clipped at zero. If all retained points are above the base, the unobserved gap between the base and the cloud is not added. If all are below it, their full span remains measurable. Translation of the plane cancels from the difference; reversing the normal also preserves the span. An error in the normal direction can still affect the projected extent.

The previous implementation loaded below-plane points but ultimately measured the retained maximum from the base origin. That final formula was wrong for the user's intended full-cloud measurement. It is archived in `audit_base_origin/`; earlier maximum and P99 versions remain in `audit_raw_max/` and `audit_p99/`.

## Unchanged point exclusion and frozen inputs

The full sorted height distribution is split at gaps >0.3 mm. Components with <=1% of all points are candidates for exclusion, and they are excluded only if their combined count is <=1% and a larger population remains. Otherwise all points are retained. Substantial separate populations are preserved. No parameter uses GT. P99 is diagnostic only.

Exactly 94 points in 3 configurations are excluded, identical to the preceding distribution filter: 67 in IIa4.5/R10/JOINT, 10 in Ip20/R10/005, and 17 in Ip8.8/R5/004. Original geometry is never deleted or fitted. `EXCLUDED_HEIGHT_POINTS.npz` records registered vertex IDs, source IDs and original vertex IDs.

All 1,153 frozen trusted HERO sources are reused through their M4 rigid and BASE-FIRST-003 axial transforms. Fourteen JOINT configurations replace their 28 duplicated single-video configurations, leaving 65 configurations and 39 acquisition groups. No rejected cross-video registration is introduced. Source-specific vertices retain their original sampling density and overlap multiplicity; no area or independence weighting is added.

## Recomputed results

- 50 configurations / 35 groups are measurable. Four groups (15 configurations) have no HERO; they remain unavailable. GT heights exist for all 39 groups.
- **44 of the 50 measurable configurations retain points below the original plane.** Both extremes and below-plane counts are exported in the CSV and selection receipt.
- IIa4.5/R10: retained minimum -0.444459 mm, maximum 0.584875 mm; full height 1.029334 mm; GT 1.000000 mm; signed error +0.029334 mm (+2.9334%).
- Ip20/R10/005: retained minimum -0.360541 mm, maximum 28.383281 mm; height 28.743822 mm; GT 31.180536 mm.
- Group average absolute percentage error: **17.992910%**; median absolute percentage error: **14.942067%**.
- Group mean signed percentage error: 2.199682%; median signed percentage error: -7.072680%.
- Group MAE: 0.913412 mm; median absolute error: 0.731256 mm; RMSE: 1.146262 mm; mean signed error: -0.332194 mm.
- The 50-configuration MAPE is 17.798164% and median absolute percentage error is 14.969796%; these configuration-weighted values are separate from the requested group-weighted results.

Each group still reports the largest final configuration height, selected without GT. Eight groups change which configuration supplies that maximum because the definition now includes both extremes. These are deterministic consequences of the stated group rule, not GT-based selection. The table below and the 65-configuration CSV retain the contributing configuration.

| Group | Previous configuration | Full-span configuration |
|---|---|---|
| GP_Ip_12.0mm_closed_R5_single_refY | 005 | 004 |
| GP_Ip_5.6mm_closed_R10_single_refY | 005 | 004 |
| GP_Ip_7.1mm_closed_R10_single_refY | 005 | 004 |
| GP_Is_10.5mm_closed_R10_single_refY | 005 | 004 |
| GP_Is_18.0mm_closed_R10_single_refY | 005 | 004 |
| GP_Is_18.0mm_closed_R5_single_refY | 005 | 004 |
| GP_Is_8.8mm_closed_R10_single_refY | 005 | 004 |
| GP_Is_8.8mm_closed_R5_single_refY | 004 | 005 |

After this source selection, 4 group results inherit historically supported bases and 31 inherit weak bases. These flags are retained as historical diagnostics; they are not a new direction-quality classification. Base offset no longer affects height, while normal-direction uncertainty remains. The GT exports contain 25 distinct mesh hashes; 39 acquisition groups are not 39 established independent specimens.

## GT, evaluation and limitations

GT height remains max(Z)-min(Z) from the original Blender evaluated-world mesh converted with the original METRIC units. No GT placement, scale, source matching or geometry changes were introduced. DXY identity corrections (Ip2.9 -> Ip2.8 and Is6.5 -> IIa6.5) are preserved. Signed percentage error is (H - GT) / GT * 100; absolute percentage error is its absolute value. Mean and median exclude unavailable groups rather than substituting zero.

The simple height-component rule can miss continuous spikes and can exclude a genuine sparse detached tip. Source sampling and repeated evidence affect counts. The full span is of observed trusted HERO points, not proof of full anatomical coverage. No missing bottom is inferred. An inaccurate normal or misregistered points can still bias the span.

The underlying frozen 003 corrections inherit historical 002 calibration, including body-related hypotheses. This task performs no new body, head, stalk or GT-driven fitting. It uses all frozen trusted observations rather than a newly isolated FIT-only subset. Original raw measurements were frozen before this task first loaded GT geometry, but the user-directed metric revisions are post-review changes and are not presented as fresh blind validation.

## Deliverables and verification

- [Local gallery](index.html): actual HERO elevation, full signed height distribution, upper and lower retained levels, and scalar GT comparison. The orange measurement segment joins the two retained projection levels. The old base line is shown for reference only.
- [Group comparison plot](GROUP_HEIGHT_COMPARISON.png), [agreement plot](HEIGHT_AGREEMENT.png), [39-group CSV](GROUP_HEIGHT_COMPARISON.csv), [65-configuration CSV](CONFIGURATION_HEIGHT_COMPARISON.csv).
- `SELECTED_HEIGHTS.json`: both extreme original vertices, projection levels, point counts above/below the original base, outlier identities, distribution statistics and component decisions.
- `HEIGHT_POLICY.json`, `HEIGHT_SELECTION_FREEZE.json`, `PREDICTION_FREEZE.json`, `GT_HEIGHTS.json`, `VERIFICATION.json` preserve the method and provenance.
- Reproduce: `bash experiments/TASK-024-REGISTERED-HERO-HEIGHT/reproduce.sh`, using the existing pinned environment and frozen local historical assets.

Eleven analytic tests include mixed-sign point heights, a cloud entirely below the plane, invariance to base translation and normal reversal, sparse-island exclusions, continuous tips and the population cap. Independent full-batch verification checks all 50 retained spans and lower/upper vertices, below-plane counts, unchanged outlier identities, cancellation of plane offset, 39 GT heights, group choices and errors. The gallery has 52 English PNGs and is checked for missing local links.

## Per-group full-span comparison

| Group | Config | Lower mm | Upper mm | Span mm | GT mm | Error mm | Absolute error % | Retained below-base points |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| IIa 14.0 mm / R10 | JOINT | 0.023 | 1.743 | 1.720 | 1.600 | 0.120 | 7.479 | 0 |
| IIa 14.0 mm / R5 | JOINT | -0.629 | 2.057 | 2.686 | 1.600 | 1.086 | 67.889 | 13542 |
| IIa 22.0 mm / R10 | 006 | -0.780 | 4.603 | 5.383 | 4.400 | 0.983 | 22.332 | 4928 |
| IIa 22.0 mm / R5 | 005 | -1.078 | 5.015 | 6.093 | 4.400 | 1.693 | 38.474 | 19338 |
| IIa 4.5 mm / R10 | JOINT | -0.444 | 0.585 | 1.029 | 1.000 | 0.029 | 2.933 | 18798 |
| IIa 5.2 mm / R10 | 001 | -0.743 | 0.794 | 1.537 | 1.100 | 0.437 | 39.729 | 24474 |
| IIa 9.5 mm / R10 | JOINT | -0.204 | 1.437 | 1.640 | 1.900 | -0.260 | 13.676 | 5165 |
| IIa 9.5 mm / R5 | 004 | -0.375 | 1.817 | 2.193 | 1.900 | 0.293 | 15.398 | 1672 |
| Ip 10.3 mm / R5 | JOINT | -0.616 | 10.842 | 11.458 | 12.714 | -1.256 | 9.880 | 1044 |
| Ip 12.0 mm / R10 | 005 | -0.607 | 13.657 | 14.264 | 16.100 | -1.836 | 11.403 | 424 |
| Ip 12.0 mm / R5 | 004 | -0.228 | 12.847 | 13.075 | 16.100 | -3.025 | 18.789 | 43 |
| Ip 2.8 mm / R10 | JOINT | -0.380 | 1.906 | 2.287 | 3.050 | -0.763 | 25.023 | 857 |
| Ip 2.8 mm / R5 | NONE | N/A | N/A | N/A | 3.050 | N/A | N/A | 0 |
| Ip 20.0 mm / R10 | 005 | -0.361 | 28.383 | 28.744 | 31.181 | -2.437 | 7.815 | 259 |
| Ip 4.0 mm / R10 | 004 | -0.938 | 2.582 | 3.520 | 4.366 | -0.846 | 19.385 | 8209 |
| Ip 4.0 mm / R5 | JOINT_005_006 | -0.221 | 2.308 | 2.529 | 4.366 | -1.836 | 42.064 | 566 |
| Ip 4.7 mm / R5 | NONE | N/A | N/A | N/A | 7.074 | N/A | N/A | 0 |
| Ip 5.6 mm / R10 | 004 | -0.059 | 5.876 | 5.935 | 7.413 | -1.478 | 19.933 | 3 |
| Ip 6.2 mm / R10 | 004 | -0.230 | 6.487 | 6.717 | 7.900 | -1.183 | 14.980 | 132 |
| Ip 6.2 mm / R5 | JOINT | -1.518 | 5.729 | 7.247 | 7.900 | -0.653 | 8.271 | 18835 |
| Ip 6.4 mm / R10 | JOINT | 0.301 | 6.769 | 6.468 | 7.843 | -1.375 | 17.536 | 0 |
| Ip 7.1 mm / R10 | 004 | -0.178 | 8.225 | 8.403 | 9.134 | -0.731 | 8.006 | 186 |
| Ip 8.8 mm / R10 | JOINT | -0.469 | 8.863 | 9.333 | 10.237 | -0.904 | 8.831 | 1567 |
| Ip 8.8 mm / R5 | 005 | -0.699 | 8.813 | 9.513 | 10.237 | -0.724 | 7.073 | 303 |
| Ip 9.7 mm / R5 | 004 | -0.392 | 10.242 | 10.634 | 11.843 | -1.209 | 10.207 | 1035 |
| Is 10.5 mm / R10 | 004 | -0.031 | 3.115 | 3.146 | 3.698 | -0.553 | 14.942 | 6 |
| Is 10.5 mm / R5 | NONE | N/A | N/A | N/A | 3.698 | N/A | N/A | 0 |
| Is 14.0 mm / R10 | NONE | N/A | N/A | N/A | 4.718 | N/A | N/A | 0 |
| Is 14.0 mm / R5 | 004 | -0.607 | 5.519 | 6.127 | 4.718 | 1.409 | 29.864 | 2384 |
| Is 18.0 mm / R10 | 004 | -0.593 | 6.999 | 7.593 | 6.987 | 0.606 | 8.670 | 2026 |
| Is 18.0 mm / R5 | 004 | -1.386 | 7.206 | 8.592 | 6.987 | 1.605 | 22.971 | 8895 |
| Is 4.8 mm / R10 | 004 | -0.955 | 1.302 | 2.257 | 1.800 | 0.457 | 25.400 | 22346 |
| Is 4.8 mm / R5 | JOINT | -0.479 | 1.386 | 1.866 | 1.800 | 0.066 | 3.661 | 3526 |
| IIa 6.5 mm / R10 | JOINT | -0.815 | 1.269 | 2.083 | 1.430 | 0.653 | 45.670 | 21316 |
| Is 7.0 mm / R5 | 004 | -0.280 | 2.122 | 2.402 | 2.340 | 0.062 | 2.638 | 6633 |
| Is 7 mm / R10 | JOINT | -1.032 | 1.387 | 2.419 | 2.340 | 0.079 | 3.362 | 104837 |
| Is 8.8 mm / R10 | 004 | -1.049 | 2.570 | 3.620 | 3.520 | 0.100 | 2.831 | 12515 |
| Is 8.8 mm / R5 | 005 | -0.794 | 3.221 | 4.015 | 3.520 | 0.495 | 14.067 | 4359 |
| Is 9.79 mm / R10 | JOINT | -0.102 | 3.090 | 3.192 | 3.920 | -0.728 | 18.569 | 75 |
