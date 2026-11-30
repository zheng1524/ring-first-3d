# 007 replay

Original worktree:
`/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-GROWTH-007`

For a fresh Git checkout, restore the losslessly packed raw run evidence before opening candidate links or verifying COMPLETE files (run from the task directory):
```bash
tar -xzf evidence/FULL_RUN_EVIDENCE.tar.gz
```
`evidence/PACKED_EVIDENCE_MANIFEST.json` records every member hash; all568 members were verified against original bytes. Directly reviewable reports, tables, final meshes and48PNG remain ordinary versioned files. Existing local delivery already contains the unpacked evidence.

All predictions use original003/P0;005/006 final meshes are comparison only. CPU runtime is inherited via code/python007.sh; no upstream model rerun.

In a **fresh task replay folder** next to the frozen task, copy code/,config.json,CASES.json and evidence/KERNEL_HASHES.json. Keep the sibling frozen005/006 implementations available. Do not copy prediction files, COMPLETE or PREDICTION_FREEZE into a fresh replay. All source asset references are explicit absolute paths to this workspace; the task is reproducible here, not a portable raw-video-to-mesh distribution.

From the replay folder:
```bash
bash code/python007.sh -m pytest -q code
bash code/python007.sh code/run007.py
bash code/python007.sh code/run007.py --control
```

Do not rerun prediction in the frozen delivery. A partial failed run retains FAILURE/candidates; use a separate replay for a clean repeat rather than deleting evidence. Completed predictions are checked against code/config/case hashes before cache reuse.

New groups' necessary small cache files are protected in `evidence/protected_inputs/`. Read MANIFEST.json for original paths/hashes. `RECOVER.py` writes into a separate recovery root and verifies content; it deliberately refuses to overwrite original read-only caches. Restoring elsewhere also requires explicit path remapping through all nested manifests; no silent substitutions.

After all14 predictions complete, preserve the original protocol and execute the same separate diagnostic arm (it never changes P2):
```bash
bash code/python007.sh code/boolean_diagnostic007.py --group GP_Ip_10.3mm_closed_R5_single_refY --configuration JOINT
bash code/python007.sh code/boolean_diagnostic007.py --group GP_Ip_12.0mm_closed_R10_single_refY --configuration 004
bash code/python007.sh code/boolean_diagnostic007.py --group GP_Ip_12.0mm_closed_R10_single_refY --configuration 005
bash code/python007.sh code/posthero007.py
bash code/python007.sh code/diagnostics007.py
bash code/python007.sh code/freeze007.py
```
`freeze007.py` expects the input audit/readonly-controls/protected-input and Boolean-protocol receipts; copy these manifests from the delivery, preserve original source paths, and regenerate any replay-local receipt paths. They are not substitutes for checking the original source hashes.

Only after freeze, independently verify each original GT binding/units. The delivered new-group audit is evaluation-only evidence and must not enter prediction code. Then:
```bash
bash code/python007.sh code/gt007.py --prepare-manifest --extra-entries evidence/GT_NEW_GROUP_AUDIT.json
bash code/python007.sh code/gt007.py
bash code/python007.sh code/compare007.py
bash code/python007.sh code/gallery007.py
bash code/python007.sh code/gallery007.py --gt
```
Do not rerun Boolean diagnostics or prediction in a frozen delivery. The gallery verifies and preserves any already-frozen presentation receipt. Main/contour controls are paired tests; Boolean candidates remain separate diagnostics, even where their gates pass.

Scientific gates are in PLAN.md/config.json; PLAN is the pre-run protocol, not a live completion checklist. Actual completion and failures are recorded in the report/RESULT/COMPLETE. All selected/raw candidates are included in the delivery; masks and imagery are in the source retention manifest.

Runtime uses the existing mainline Python, PyTorch, PyTorch3D, Open3D and Blender installation. Original RGB/HERO/CAD/DXY and 003/005/006 assets remain retention dependencies; full videos, model weights and environments are not uploaded.
