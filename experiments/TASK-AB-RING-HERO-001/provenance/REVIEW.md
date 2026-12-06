# Independent review and resolutions

Two review passes examined the task-specific changes against the PM document. No source files were edited by the reviewer.

1. Common-A results existed numerically but their figures/deltas were missing. Verified that all five support masks differ, then added all 15 paired figures, 10 paired deltas and common-A montage columns. The report uses common-A results for depth conclusions.
2. Audit originally allowed missing 1B output. It now requires all ten 1B rows, the full five-case method matrix, all expected figures/deltas, and recomputes scores from stored predictions. Final delivery has 50 distinct case/method rows, including seven NA rows.
3. Input failures initially could stop subsequent cases. Added per-case freeze/control failure records. All real frozen assets in this execution verify successfully; no asset recovery or inference was needed.
4. Fixed SIFT settings are asserted against the reused implementation's defaults.
5. The first development seed included held tracks. Added a training-only seed boundary and a regression test; all five cases were rerun uniformly. First-pass outputs remain local under development_seed_leakage and are excluded from official tables.
6. Confirmed no frozen B pose/Mask/CAD enters the SIFT numerical solver or scale computation. Earliest/latest A-video scale anchors exclude target B and cannot be replaced when invalid.
7. Verified exact M4 candidate graph: 16 original Is48 frames, all 120 unordered pairs, including 64 cross-video pairs. Pinned real2.make_tracks sets pair_offsets=range(1,len(frames)); TRACK_FROZEN records no_geometry_or_heldout_filter_in_matching=true. No Ring pose candidate prescreen needed removal.
8. Verified Is48 local native hashes and LOCAL camera identity. Added explicit checks of native hash and T_local_to_common @ native_C == selected COMMON_C. Corrected LOCAL source vertices reproduce frozen COMMON vertices within 3e-14 mm; transforms are validation-only for SIFT assembly.
9. All BA runs hit max_nfev=60 with success=false. Report explicitly distinguishes budget-limited, geometry-gate-passing estimates from converged optimization. No independent correspondence accuracy is claimed.

Evidence: metrics/HISTORICAL_REPLAY.json, metrics/DEPTH_CHECKS.json, metrics/AUDIT.json, logs/FINAL_TESTS.txt and the per-case pose RESULT/EDGES files.
