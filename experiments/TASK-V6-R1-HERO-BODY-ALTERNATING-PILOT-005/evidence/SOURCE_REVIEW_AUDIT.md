# 005 A1 source review adapter

`code/source005.py::propose_sources(data,b0=None)` returns `(proposed_b, info, arrays)`; the root route must still accept/reject against the full fixed Body observation domain. No Body/GT is read by the solver, and HOLDOUT is excluded from crossview acceptance.

Reuses frozen 003 `OVERLAP.npz` raw points/rays/normals/indices, `alignment003.equations` and its shared Target/Support + video/direction weights, and unchanged `source_mesh`, `crossview_domain`, `crossview_score`. Residuals are recalculated at the **final003** foreground and background offsets; the stored offset at002 is not reused. No old global config is modified.

New bound is ±0.05 mm and total bound ±0.4 mm. Solver retains003 0.12 mm relative sigma, 0.15 mm incremental prior, 0.03 mm common prior and 0.12 prior multiplier. At least12 foreground and12 independently constructed background correspondences, same-sign foreground/background solutions and agreement≤0.06 mm are needed. Restricted proposals are checked again for evidence, then the whole fixed foreground weighted-square objective and independent FIT crossview Mask/P/Q gate are checked with fixed backtracking1,1/2,…,1/16,0. Existing003 FIT thresholds (outside fraction+0.02, mean outside/P/Q excess+0.5px) are unchanged.

Only foreground axial scalars are proposed. Background stays at003 and is explicitly reported unchanged. There is no body attraction, per-point displacement or video rigid adjustment. Sparse/no independent background evidence returns unchanged003 and a reason. A1 alone is never reported as an accepted complete candidate.

Tests: `bash code/python005.sh code/test_source005.py` — 4 synthetic contracts pass: no-evidence zero, total/increment bounds with real residual reduction, missing/opposite-sign background rejection, inactive-source freeze. Tests failed on missing implementation before code was added. No patient/scientific optimization or GT read was executed by this subtask.


Review correction: A1 excludes explicit HOLDOUT-reference sources and every foreground/background pair incident to them, matching `Domain.source_fit` exactly. Their deltas are asserted zero. Full original pair matrices, denominators and before/after statistics are still retained under `full_pair_reporting_only`; they do not select a correction. Upstream frozen HERO Support can include held RGB, so held evaluation is not claimed to be independent new-image evidence. Five synthetic contracts now pass, including held-source freeze and pair exclusion.


Final holdout isolation: source_fit_mask(frames,sources) independently matches ledger reference indices and raw Target/Support frame numbers; source_fit_weights recalculates original correlation/video/direction weights only on retained sources. Actual R1 metadata confirms frame(index=1,id=raw_000035) and source(reference=12,target=660,support=[330,413,495]); these namespaces are not interchanged. Every held-associated source is excluded from solver pairs and crossview gate aggregation. All sources and original pairs remain independently reported. Original003 geometry may already encode held images upstream;005 cannot retroactively remove that upstream dependence. Six control tests pass, including namespace separation and held-Support exclusion.
