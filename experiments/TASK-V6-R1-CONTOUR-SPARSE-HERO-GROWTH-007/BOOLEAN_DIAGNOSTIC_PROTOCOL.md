# 007 additive embedded-Sweep / Boolean diagnostic

Recorded before execution; no GT geometry/manifest accessed. The main shared-rim spline candidates have produced self-intersection and per-frame FIT-mask rejections. This diagnostic isolates attachment/backend failure from the observed contour seed itself.

- Read each selected Ip configuration's P1, preselected raw anchors, and both actual saved ALPHA_1p0_SWEEP proposals. No STEP024, new seed, changed camera, or final005/006 input.
- Apply historical bac3fc89 `embedded_sweep.prepare`, `EmbeddedSweep.generate`, and repaired exact Blender `union_mesh.union` to the current P1 Body. Preserve actual operands, requests, returned meshes and errors.
- Compare against P1 and original P0 with the same sparse-anchor/each-FIT-view gate, numeric Ring/image gates and base checks. Additionally use original recovery mesh-integrity/preserved-region checks and per-CAD local collision measurements; all new operand surfaces require zero additional material penetration within numerical epsilon.
- Start with the two Ip10.3 candidates; apply the identical two-candidate procedure to Ip12 once available. No favorable-case screening.
- Zero additional optimizer steps initially. This tests whether changing attachment resolves self-intersection; a remaining FIT mismatch does not warrant automatically refitting the whole scene.
- Diagnostic outputs live under `BOOLEAN_DIAGNOSTIC`, never replace P2 or BODY_FROZEN. Even a passing candidate is an unadopted diagnostic, not accepted main growth or anatomical restoration.
- Freeze these artifacts before GT access; show residual uncertainty and all failures.
