# TASK-023B — Fast staged reconstruction update

## Scope and execution

User-authorized staged execution: finish the six existing TASK021 head cases, then run ten additional acquisition groups; stop after verifying the batch is actually running. No full 65-configuration launch. All delivered scientific figures are English.

The previous 93-configuration estimate included redundant single videos and integration work. The frozen003 catalogue contains 14 qualified JOINT configurations covering 28 single configurations. Removing exactly those singles leaves **65 configurations across 39 acquisition groups**. Unjoined videos remain. These are acquisition/configuration denominators, not 65 independent physical specimens. No registration qualifications are expanded.

Baseline branch: `exp/TASK-022-FROZEN-HEAD-STALK-PILOT`, starting commit `17221262657fdeb5371b72f8995f1df1449b4de0`. Geometry lineage: R1 -> M4-002 -> BODY-INIT-002 -> BASE-FIRST-003 -> real HERO018 -> no-forced-contact020 / real-arc021 -> independent-morphology022 -> maximum solid IoU023A. Original worktree and historical research assets remain read-only.

## Reuse and common workflow

See [PLAN.md](PLAN.md) for the stage composition table. New code adapts interfaces and schedules existing kernels. The six existing heads are reused without refitting. The two user-approved TASK022 connected solids are reused byte-for-byte, including their previously inferred connections. Their historical manual connectedness adoption is explicitly distinguished from evidence-only automatic acceptance; their data-only limitations are not erased.

New groups use the same A/B route as the six inherited heads: eligible FIT HERO sources, original parent exclusion, unchanged018 pair selection and stitch, removal of the shared body translation as in021, unchanged020 head objective, one021 real-arc update when eligible. No four-cell ablation grid or repeated video run. Complete eligible FIT frame sets are used downstream; only the021 head-arc objective selects a subset. A/B, IDs, Ring, cameras, units and existing FIT/holdout partition are retained.

A shared predeclared head quality gate rejects an update if inclusion of trusted convex head samples falls by >5 percentage points versus AB_BASE. The denominator is `head & reliable_inward`, using signed distance <=0.12 mm; it differs from older all-HERO containment summaries. The gate uses no GT or holdout metric. Head/body dimensions are never scaled to nominal labels.

The022 descriptor/classifier uses normal, curvature and localized spatial distribution. Signed distance is descriptive only. At most one largest independent region is proposed with the existing ellipse-sweep kernel. A detached proposed tube is extended along its proximal tangent to the actual head intersection when possible. Geometry, native depth, FIT visibility and counter-evidence gates remain unchanged for new decisions. A failed candidate remains diagnostic; the formal result retains the head. No head is forced to touch the base.

## Six completed existing cases

| Case | Final decision | Solid IoU |
|---|---|---:|
| Ip10.3 / R5 / JOINT | Reuse approved head + stalk + connection | 0.84423 |
| Ip20 / R10 / 005 | Reuse approved head + stalk + connection | 0.84837 |
| IIa4.5 / R10 / JOINT | Head only; no independent morphology | 0.66550 |
| Is4.8 / R5 / JOINT | Head only; no eligible real-arc update or independent morphology | 0.33429 |
| Ip8.8 / R10 / JOINT | Candidate retained diagnostically; formal head only | 0.67124 |
| Ip12 / R10 / 005 | Reject updated head; retain AB_BASE | 0.23418 |

Ip8.8: independent candidate wall area 1.3207 mm²; newly explained native area 0.4189 mm². The proposal fails geometry/curvature compatibility and complementary support; 16 FIT frames contradict it. This is not silently labelled a successful stalk. A receipt-path adapter error occurred after the original stage had finished; the receipt was repaired from its existing outputs without refitting or changing geometry/selection. The original failed receipt and trace are retained locally.

Ip12: trusted convex-head inclusion drops from 88.73% to 63.90%, triggering the common gate. No stalk is added to conceal that head failure. Is4.8 and Ip12 scores remain poor; successful execution does not imply accurate reconstruction.

[Six English figures](existing_six.html) · [Overview](EXISTING_SIX_OVERVIEW.png) · [Six-case metrics](EXISTING_SIX_METRICS.csv) · [Live gallery](index.html)

## DXY / Blender identity

[GT_IDENTITY_MAP.json](GT_IDENTITY_MAP.json) covers all39 acquisition groups using frozen DXY39 as the primary identity source, historical author-model bindings and original Blender hashes. It has 15 cached historical bindings, 19 explicit original-model bindings, 3 corrected DXY bindings and 2 model-name identifier bindings (Ip4, R5/R10). The two name-based bindings do not establish independent physical specimen tracking.

Frozen DXY corrections are honored: legacy `Ip2.9` group IDs display **Ip2.8** and bind `01p-2.8-`; legacy `Is6.5` displays **IIa6.5** and binds `02a-6.5`. Original group IDs remain unchanged. An early progress message incorrectly described Is6.5 as missing GT based on an older table; the frozen DXY correction supersedes that statement. Original evaluated Blender world transforms and METRIC `scale_length * 1000` are used, never nominal rescaling. The historical exporter is invoked through a lock adapter; ambiguous objects/units/identities yield NOT_EVALUABLE, not an invented GT.

## Evaluation and validation

Each prediction freezes before paired FIT/HOLDOUT image evaluation or reading GT shape geometry. Head and final solid use the same camera/Ring first-hit rules. FIT and HOLDOUT totals are separate in the metrics table. Maximum-overlap registration uses the unchanged023A double-precision solid Boolean IoU optimizer, scale1 rigid motion of the complete reconstruction, 24 deterministic random starts plus identity and three explicit flips, angularly diverse coarse starts and fine refinement. All candidates are uniformly rescored; best found is not claimed to be the mathematical global optimum. Existing two023A results are reused after exact source hash checks. Alternative distinct poses and score gaps remain in each RESULT.json.

Dxy is the maximum distance on the XY projected convex hull; height is GT-axis Z range; volume includes the complete closed final solid. GT remains in original millimetre axes. One saved final matrix drives both figures and metrics. This is an evaluation-only Oracle shape alignment, not deployment pose validation.

Fresh verification: analytic geometry tests **3 passed**; six prediction-freeze file sets match; original two final hashes match; figure matrices equal scoring matrices; selected scores equal maximum rescored candidate scores; paired frame evaluation exists for all six. See [VERIFICATION.json](VERIFICATION.json).

### Literal I/O qualification

[IO_PROTOCOL_AUDIT.json](IO_PROTOCOL_AUDIT.json) discloses an inherited validator issue: for the first nine new captures, the003/002 asset validator parsed and discarded held-out DXY JSON before the array/image guard was installed. Those values were not supplied to source selection, the head fit or candidate decisions; held observation arrays, curves and images were excluded. The adapter now defers even that unused JSON parse while preserving hash/qualification checks. Earlier exposure is not erased. These historical groups and the current results must **not** be presented as a strict independent blind test. No GT shape was used to fit or select reconstruction geometry.

## Ten-group batch and recovery

Ordered additional group IDs: IIa14_R5, IIa95_R10, IIa52_R10_004, Ip29_R10 (display Ip2.8), Ip62_R5, Ip64_R10, Ip56_R10_004, Is65_R10 (display IIa6.5), Is7_R10, Is979_R10. They have 16,16,7,9,7,11,7,4,6,4 eligible FIT HERO sources respectively before A/B selection. All follow the same newly adapted route and budgets.

Durable worker: `runtime/PROGRESS.json`, per-case/per-stage logs, heartbeat and PID. A file lock prevents duplicate workers. Subprocess isolation keeps frozen prediction and evaluation separate. Verified checkpoints resume without refitting completed heads. Failed stages are retained and never counted as scientifically complete. The gallery and metrics refresh after each case. Launch/resume from the workstation:

```bash
/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-022/experiments/TASK-023B-FAST-STAGED-UPDATE/start.sh
```

The detached worker was launched with PID47631. Live state, rather than this document's snapshot, is authoritative. Typical measured full new-case stage sums were approximately35–70 seconds on this workstation; startup/integration time is separate. This replaces the earlier multi-hour coarse estimate for this reduced pilot. No expansion beyond these ten groups is authorized or scheduled.

## Final handoff snapshot

Ten additional groups completed; all40 stage subprocesses exited0. No additional group was launched. Full gallery: [all_results.html](all_results.html); table: [ALL_16_METRICS.csv](ALL_16_METRICS.csv); stage timings: [BATCH_COMPLETION.json](BATCH_COMPLETION.json).

| New case ID | Final decision | IoU |
|---|---|---:|
| IIa14_R5 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.83834 |
| IIa95_R10 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.59284 |
| IIa52_R10_004 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.40180 |
| Ip29_R10 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.58745 |
| Ip62_R5 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.56014 |
| Ip64_R10 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.75827 |
| Ip56_R10_004 | HEAD_ONLY_WITH_LOCAL_COLUMN_CANDIDATE | 0.70388 |
| Is65_R10 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.62942 |
| Is7_R10 | HEAD_ONLY_CANDIDATE_FAILED | 0.42448 |
| Is979_R10 | HEAD_ONLY_NO_INDEPENDENT_MORPHOLOGY | 0.54917 |

No automatic stalk adoption in these ten new groups. Candidate presence and rejection are recorded per case; this is a conservative pilot outcome, not proof that the lesions have no stalk.

Final I/O audit count is9: the ninth capture was already in flight when the adapter correction was installed. The earlier progress message counted8 completed captures. The final JSON list is authoritative. Scientific results and figures were not changed by this audit correction.
