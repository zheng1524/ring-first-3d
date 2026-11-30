# 008 post-freeze original GT audit

Prediction freeze verified before GT access: `0c6009efac9343d5d21f49eab5bf561d529f3c45f22779d7e2b8edada4b5196e`, all 5,217 file hashes matched. GT never selected a prediction or changed scientific settings.

All 8 named specimen groups have VERIFIED original Blender assets; actual missing original assets: **0**. `GT_IDENTITY_AUDIT008.json` contains full source paths/hashes, DXY rows, historical specimen mappings, units, and object inventories. `GT_MANIFEST.json` adds content-addressed backups of the small original `.blend` files via `gt008.prepare_manifest`.

Identity rule follows the explicit current user authorization: R5/R10 and single/double refY are acquisition conditions of the same named specimen. The unchanged DXY field `entity_identity_verified=False` is retained as a historical table limitation; we do not claim a new independent tracking audit.

| 008 group | Original model | Evidence |
|---|---|---|
| IIa4.5 R10 | 02a-4.5-1 | Exact historical group/specimen mapping; original005 hash verified |
| IIa5.2 R10 | 02a-5.2-1.1 | Exact historical group/specimen mapping; original005 hash verified |
| IIa9.5 R10 | 02a-9.5-1.5 | Same named specimen as mapped R5; frozen DXY same-prior linkage and explicit current identity rule |
| Ip10.3 R5 | 01p-10.3-（10.3、10.3、12.7） | Exact historical mapping; original005 hash verified |
| Ip12.0 R10 | 01p-12- | Exact historical mapping; original005 hash verified |
| Ip2.9 R10 | 01p-2.8- | Authoritative frozen DXY alias to original hash `7b46e584817bb62ba4cdf3bf27035bb5b703885a2526470164d7dc9ccb56efbf` |
| Is10.5 R5 single | 01s-10.5-3.7 | Exact historical mapping shared with double condition; original005 hash verified |
| Is4.8 R5 single | 01s-4.8-1.8 | Historical R5 double/R10 single map to the same original; frozen DXY linkage and explicit current identity rule |

All 8 originals were freshly exported with the unchanged005 extraction kernel, Blender 5.0.1, disabled autoexec, evaluated object world transform, then native METRIC `scale_length * 1000`. Every scene has one mesh object. No nominal scaling, surface fitting, geometry modification, or cap removal occurred. In particular, the IIa9.5 directory suffix “1.5” does not override its actual native Z extent of 1.90000011 mm.

Post-extraction validation rehashed all 8 originals, 8 exports, and 8 backups. All 5 previously available005 exports were reproduced with exactly equal `V` and `F` arrays. The readonly007 freeze verified 4,603 files; all 11 MAIN configurations have identical P0 `V`, `F`, `F_solid`, and `b` arrays, shapes, and dtypes (`COMPARE007_P0_PREFLIGHT.json`).

All author files lack material/basecap labels. Retain the complete original GT surface, including any unlabeled base; prediction uses material `F`, excluding inferred cap. This denominator is explicit. Volume comparability is false for every group, so volume/IoU remain `NOT_EVALUABLE_CAP_SEMANTICS`.

Evaluation uses frozen005 kernels: 6,000 surface samples, 24 initial rotations, 60 iterations, scale fixed to 1, seed 5005. Report independent per-state SE(3) alignment and shared P0 alignment, bilateral mean/P95, precision/coverage/F-score at 0.25/0.5/1 mm, native XZ/YZ triangle-plane sections and native-Z height. These are shape-alignment metrics; deployment/video/Ring pose is unknown. Same-P0 readonly007 comparison uses this new GT manifest, never its old missing-GT conclusions.

## Actual evaluation

All 14 configurations (11 MAIN + 3 ablations), 28 P0/P2 states, and 8 specimen groups evaluated. Per-state evaluator budget, scale 1, fixed-P0 transform identity, unknown-cap status, all result hashes, and the 5,217 prediction hashes were reverified. Full bilateral/coverage metrics: `GT_SHAPE008.csv`; native sections and heights: each `GT_SHAPE.json`; verified aggregate: `GT_SUMMARY008.json`.

MAIN configuration mean independent symmetric distance: 0.376407 → 0.375720 mm; mean symmetric P95: 0.909698 → 0.911299 mm; GT coverage at 0.5 mm: 0.681561 → 0.682879. Fixed-P0 mean distance: 0.376407 → 0.375759 mm. MAIN mean-distance counts are 8 improved, 2 worse (IIa9.5 and Is4.8), 1 unchanged (severe initial CAD rejection).

Equal weighting across the 8 specimens, first averaging multiple configurations within each specimen: independent mean 0.353618 → 0.353218 mm; P95 0.882535 → 0.884438 mm. Fixed-P0 mean 0.353618 → 0.353521 mm, while GT coverage at 0.5 mm decreases 0.687333 → 0.686813. These small, mixed changes do not establish broad GT accuracy improvement.

Runtime orchestration only: two disjoint group workers, no shared CSV/receipt writes; one parent aggregates cached results. The old sequential evaluator was stopped after preserving completed configuration outputs. Driver hashes identify the exact orchestration version in each result; scientific005 kernel, prediction data, and fixed evaluation settings are unchanged. Both worker aggregation isolation tests failed before their changes and passed afterward; full GT suite: 9 passed (`TEST_GT008_PARALLEL.txt`).

Readonly007 comparison completed for all 11 identical-P0 configurations against the newly audited GT: `COMPARE007_GT.json`/`.csv` (44 paired state rows), with `COMPARE007_GT_SUMMARY.json`. Comparing final P2, 008 vs 007 configuration mean independent distance is 0.375720 vs 0.371134 mm (worse), P95 0.911299 vs 0.932945 mm (better), GT coverage at 0.5 mm 0.682879 vs 0.686606 (worse). Fixed-P0 mean distance is 0.375759 vs 0.373061 mm (worse). Eight-specimen macro independent mean is 0.353218 vs 0.349936 mm (worse), P95 0.884438 vs 0.900224 mm (better). Mean-distance counts: 008 better 4, worse 6, equal 1. Ip12/004 accounts for the largest regression, 0.334776 mm (007) → 0.381694 mm (008). These mixed metrics do not support an overall GT superiority claim.

Final verification: all 5,217 frozen008 files and 4,603 frozen007 files matched; all 11 paired source arrays and evaluated result hashes verified (`GT_FINAL_VERIFICATION008.json`). No upstream/old007 writes or prediction edits occurred. No Git commit was made by the GT audit worker.
