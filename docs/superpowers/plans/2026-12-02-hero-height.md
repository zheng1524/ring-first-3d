# Registered HERO height comparison implementation plan

User authorization: all-group HERO registration only, maximum HERO-to-base height, compare each group with GT. No body update or stalk generation. Single agent; English figures.

Composition inventory (approved capabilities explicitly requested by user):

| Stage | Existing entrypoint | Action | Boundary verification |
|---|---|---|---|
| Inventory | TASK-023B DEDUPLICATED_CATALOG.json | Reuse 65 configurations / 39 acquisition groups | Recompute JOINT deduplication from 93-source catalog |
| Registration | BASE-FIRST-003 alignment003.source_mesh; observations_revision.transform_samples | Replay frozen M4 rigid transforms and 003 axial biases for all trusted source faces | Hash source/index/selection/observation files; preserve original IDs; coordinate transform once |
| Base | Frozen configuration BASE.json | Reuse normalized oriented background plane; retain original reliability | No foreground-minimum fallback; weak estimates explicitly diagnostic |
| Height | User-specified max signed perpendicular distance | Small metric adapter on used vertices only | Analytic translated/rotated planes, nonunit normals, unused vertices |
| GT | TASK-023B gt_export/gt_blender_adapter; historical original Blender exporter | Reuse verified cache or invoke same exporter after measurement freeze | Original identity, world transform and METRIC unit evidence, no nominal resize |
| Report | matplotlib/csv | English plots and local gallery, group/config tables | Recompute from saved source receipts, preserve missing/weak results |

Architecture: frozen registration replay, no new optimization. All historical trusted sources are included; this is an all-observation descriptive measurement, not a new held-out validation. Historical 003 biases include inherited 002 calibration; not a claim of body-independent historical training. No rejected video relation is reintroduced.

- [x] Implement and verify analytic height boundary tests.
- [x] Replay 65 configuration inputs; save source receipts, registered HERO and highest point; freeze all predictions before GT reads.
- [x] Reuse/export original GT for all 39 groups; compute native Z range and signed/absolute/relative errors.
- [x] Per group use maximum among available configuration heights, selected before GT. Report source and weak-base status; also retain every configuration. This does not merge unqualified videos.
- [x] Write report, English comparison plots, per-configuration measurement views and HTML gallery.
- [x] Independently verify all scalar metrics and hashes, commit selected artifacts and push/read back.

User amendment during execution: retain raw max, use vertex P99 if sorted upper-tail adjacent gap exceeds 0.3 mm. Six analytic tests and all 50 decisions verified. Preserve maximum-only audit results; disclose post-review rule revision.

Latest user amendment: use the full base-normal point-height distribution. Separate 1-D components at >0.3 mm gaps; exclude only components <=1% if their combined count is <=1%. Keep substantial separated populations and all original geometry. Report maximum retained point; archive P99 results. Add distribution histograms and original/source IDs for exclusions. Eight analytic tests and all 50 configurations verified.

Latest correction: include both sides of the base in the final height formula: retained max minus retained min. Base offset is reference only. Preserve sparse-outlier rule and frozen geometry. Audit original-base-origin result, update plots to two projection levels, verify lower vertices, plane-translation and normal-sign invariance, and recompute group percentage means/medians.
