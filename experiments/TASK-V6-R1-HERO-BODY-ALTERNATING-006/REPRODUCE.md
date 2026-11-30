# 006 commands

From this experiment directory, CPU only; uses existing mainline Python/PyTorch3D environment.

```bash
bash code/python006.sh -m pytest -q code
bash code/python006.sh code/run006.py
bash code/python006.sh code/run006.py --control
bash code/python006.sh code/refine006.py --group GP_Ip_10.3 --configuration JOINT
bash code/python006.sh code/refine006.py --group GP_Ip_12.0
bash code/python006.sh code/diagnostics006.py --full-source-mesh
bash code/python006.sh code/gallery006.py
bash code/python006.sh code/freeze006.py
bash code/python006.sh code/gt006.py
bash code/python006.sh code/gallery006.py --gt-sections
```

Do not run predictions in the committed frozen directory. To replay, copy only `code`, `config.json`, `CASES.json`, `PLAN.md`, `evidence/KERNEL_HASHES.json`, `evidence/SCREEN.json`, `evidence/READONLY005_HASHES.json` to a new task directory **beside** this one. No outputs/GT manifest/freeze copied. `bootstrap006.py` resolves the sibling read-only 005 code. Keep original 003/002 consumers, R1 caches, CAD and the environment at recorded local paths. Existing absolute path/hash inputs remain pinned. Replays require no upstream inference. `run006.py` skips a complete same-key run after hash validation; `refine006.py` refuses duplicate attempts.

`P0` is the exact 005 P0 (003 initialization); `B1_ACCEPTED` is the actual A1 target. `P1` is post-B2, `P2` includes any accepted added-face seed/optimization. Additional diagnosed retry is stored separately as `REFINE_*`, preserving signed parent outputs. `FINAL_INPUTS.json` is the canonical final input interface: it selects accepted refinement or P2, never a rejected candidate. The old prefix is strictly fixed during refinement; this is not evidence of successful unrestricted joint optimization.

All `*_CANDIDATE_*.npz` are actual evaluated trials, including failures. A1 proposed fields/parameters differ from final accepted A1 fields. `D_aligned=D_raw+delta`; b003 stays fixed; camera rays and source pixels do not change. Full mapped HERO export applies the same field to original trusted vertices. Original source meshes/background remain untouched.

`config.json` retains the pre-run declarative values; two effective details are pinned in code and logged per trial: tapered tip scale is **0.55** (`tip_ratio=0.5` is unused metadata), and A1 **total** axial shift is bounded by **0.2 mm**, inclusive of the scalar. Scalar trial is ±0.05 mm. No result relies on changing these after evaluation. Runtime uses graph64 only for new-topology/refinement steps; ordinary Body graph remains32. Missing penalties use the same original P0 envelope +1.2 mm for every method and state.

GT evaluation is independent scale1 SE(3) shape alignment after freeze; it does not recover deployment pose or verify camera/Ring absolute alignment. GT exporter inputs remain those verified in005; no new Blender export or nominal-shape replacement. Re-running GT evaluation reads the original asset identity manifest; it must not be used to tune predictions. GT shape scorer lives in read-only005, referenced by symlink.
