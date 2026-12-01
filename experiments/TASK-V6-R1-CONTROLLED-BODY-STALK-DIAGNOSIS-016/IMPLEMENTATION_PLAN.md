# TASK-016 implementation plan

Current model, single agent, continuing the user's approved execution preference. Base 0df3a4e4df55ba8db5eac5c1c6828d4a0794b1fe; scientific comparator c4ba833ab78cf84c0f2a3577be371f602d643147. Execute inline with executing-plans. The task explicitly authorizes method/interface design and controlled single-factor interventions; no additional design approval required. No new mainline deployment.

## Composition before implementation
| Capability | Existing implementation | Treatment | Verification |
|---|---|---|---|
| Asset identity | Handoff known_assets, legacy manifests, 015 SOURCE | REUSE plus path resolution | hash match or explicit missing; never infer availability from Git docs |
| Controlled rendering | ring_first_3d.sim.scene.synthesize, virtual registration RUN_001 | REUSE observations first; ADAPT rigid placement inputs only if necessary | known geometry projection, depth order, units, second-view displacement |
| Controlled body change | historical bidirectional controls; handoff pilot known normal deformation if source arrays missing | ADAPT named conditional inputs, never claim end-to-end P1 | original model identity and predeclared deformation/placement |
| Real inputs | 015 context and qa/strict_entry015.install | REUSE strict FIT-only loader | all11 common P1, 120FIT/30HOLDOUT identity; IO tripwire |
| Body region and candidates | regions014.locate, candidates014.body_candidate, search008.Chart | REUSE actual methods | point-to-face-to-vertex trace and signed displacement |
| Stalk hypotheses | hypotheses015.proposal_pool, growth013.candidate, model012 | REUSE actual embedded sweep/union | actual controls, first exit, material mapping |
| Native gates and selection | accept015.finish, Domain008, Q, physical/FCL | ADAPT context/output only | same inputs/pool/budget; preserve every rejection |
| HERO batch comparison | hero015.compare_batch, hero012 candidate/source guards | REUSE baseline; diagnostic policy switch only after causal fixture | unrelated conflicting candidate cannot alter unaffected scores on fixed observations |
| Evaluation | ray_map, existing shape metrics, recorded original-frame pairs | ADAPT reports only after prediction freeze | paired denominators, oracle injected candidates separate, failure NaN |
| Report | existing Matplotlib and original image overlays | ADAPT max2 figures | mm, GT/ideal depth labels; report first page actionable priority |

## Execution
- [x] Read package, validate archive SHA256SUMS; create isolated sparse worktree. Inventory both recorded and migrated locations without writing upstream.
- [x] Resolve scenario/model/camera identities and hashes; record missing raw controls and alternative fixtures. Freeze chosen source/placement/split and input mapping before predictions.
- [x] Add focused adapter tests: c2w/axial-mm/pixel-center agreement; HOLDOUT IO rejection; fixed observation/coverage denominator; unrelated-candidate rank invariance expected to fail on baseline.
- [x] Implement code/context016.py and adapter016.py as import/path/schema boundaries, reproduce one known projection and two-view displacement. No duplicated generator or optimizer.
- [x] Implement controlled016.py orchestration calling actual 014 body/015 hypothesis/native functions on named conditional P1 fixtures. Run blind mode first. Freeze it, then separate known-candidate injection. Preserve signed target/non-target displacement and first failing stage.
- [x] Implement replay016.py: all11 history inventory; actual Ip8.8 historical013 pool insertion under unchanged015 comparison/gates; actual Ip20/005 thin-rod explanation. Separate candidate-pool intervention from score-policy intervention.
- [x] Add minimal policy intervention only if single-factor evidence supports it; identical candidate pool/observations, second model/placement counterexample, all11 light coarse replay through one entrypoint. Preserve baseline source files and exact hashes.
- [x] Freeze predictions/parameters/pool and code, then open HOLDOUT/GT in evaluation process. Report real versus ideal-camera/ideal-depth conditions separately; no GT selected production thresholds.
- [x] Write TECHNICAL_REPORT.md with first-page body/stalk symptom, first error, code entry, switched metrics and limits; <=3 ordered changes and real-environment run/check/stop procedure. Exactly2 explanatory figures, source statistics only.
- [x] Run focused tests and freeze/provenance verification, inline single-agent review, explicit curated git add, incremental commit/push, verify remote SHA.

## Bounds and stop criteria
Use existing 11 real configurations, small controlled fixtures (2-3 models where available), fixed historical search budgets. No convergence optimization. An unavailable historical fixture is not recreated from a screenshot; select another existing model/observation and report the missing causal distinction. GT-injected diagnostic meshes are never blind production successes. Correctly abstaining is valid when first-hit observations do not distinguish hypotheses. A visually plausible mesh cannot establish correctness.

## Executed scope and limits
All planned bounded diagnosis stages executed. Independent two-view raster audit was completed after initial blind runs; no adapter changed and all ten audits passed. Fresh replay places this audit first. Missing legacy E4 raw arrays are documented, conditional Ip8.8 and existing author Ip12 used instead. No claim of end-to-end controlled initialization, real deployment success, or anatomical confirmation. Single-agent inline review preserves the explicit task constraint. Full replay shell is syntax-checked; individual stages were actually run, no redundant fresh entire replay.
