# Historical stalk growth 013 implementation plan

Authorization: user directly handed over TASK and requested execution; implementation, optimizer and interface adaptations explicitly delegated. No additional approval gate is needed. Default single-agent execution. Base 12a6448537c826124a2c92b8de2de55d56783230. Existing workspace and frozen inputs remain read-only.

## Composition inventory (before implementation)

| Capability | Existing entrypoint | Inputs → outputs | Action | Verification |
| --- | --- | --- | --- | --- |
| Fixed cohort / verified P1 | 012 cohort012.records, verified_case | 003 index, 008 receipt → 11 configurations | REUSE frozen012 code and cache paths | exact P0/P1/ANCHORS hashes and coordinate identities |
| Camera / P,Q,X / HERO roles | 003 context003.old_views; 002 consume_revision.load_views | frozen observation index → calibrated frames | REUSE; ADAPT DXY source identity join | raw video/frame and image hashes; HOLDOUT exclusion |
| Attachment / direction | 011 proposal011.broad_roots (historical projection Jacobian), 012 width012 | current P1 FIT gaps → own roots, directions, widths | REUSE; direction dedup at input | no historical seed/shape constants |
| Spline proposal | 012 model012.generate_candidate | own root, common parameters → five-control spline | REUSE | historical generator identity |
| Embedded growth | historical embedded_sweep.prepare / EmbeddedSweep | proposal controls → internal proximal ellipse sweep | REUSE on every candidate | proximal SDF inside, unique first exit |
| Exterior connection | historical union_mesh.union; 008 topology008.canonicalize/mapping | P1 + tube → material surface with cap provenance | REUSE exact Boolean | connected exterior, mapping, old prefix |
| Acceptance | 011 assess_growth; 010 physical; 008 Domain; 012 audit012.fcl_candidate | candidate + frozen P0/P1 → accepted/rejected | REUSE | native FIT, CAD, self-intersection, FCL |
| Measurement / postfreeze | historical lengths.measure; 012 posteval012, prior shape evaluators | frozen P2 → holdout, fixed-scale GT | REUSE / ADAPT output routing | manifest before read; paired original frames |
| Delivery | existing matplotlib mesh helpers | actual geometry/images → limited representative PNG, local HTML + CSV | ADAPT | units, GT status, artifact existence |

No missing scientific stage; only orchestration, source accounting, local residual adapter and bounded parameter scheduling are needed. Registry exists in docs/registry/routes.yaml. 012 is an authorized pilot; this TASK explicitly requests its reproduction and historical adaptation.

## Design / fixed protocol

Use exact 012 P1, no body reoptimization. Resolve source receipts before growth. Keep original 120 FIT / 30 HOLDOUT. For growth choose at most one representative per 15 degree per-video direction bin, prefer hash-verifiable DXY frozen original frames with usable visible P; add up to four DXY originals/video only where current upstream camera identity is verifiable. Never interpolate a camera or invent an identity. Preserve excluded/candidate-only rows in CSV. HOLDOUT stays outside selection; no source montage.

Attachment selection uses current material silhouette gaps and multi-view Jacobians; no fixed historical seed. Select up to three spatially distinct roots, require at least two contributing views. Initialize widths from current gap evidence using 012 width adapter. For each root run two common ellipse width factors (0.7,1.0), then historical embedded sweep with progressive extension fractions 0.5,0.75,1.0. First round uses fraction 0.5 for all roots. Cover all 11 configurations before further rounds. At most two subsequent short rounds on best root with current parameters. No HERO gradient arm.

Define local FIT visible contour residual in pixels: symmetric mean nearest-boundary distance in fixed per-view ROI around P1-projected root plus its initial evidence direction endpoint, intersected with known pixels (P boundary; Q/X excluded from this local metric). ROI is fixed before candidate evaluation and shared across rounds. Report native and coarse resolutions separately. Aggregate equally by video/direction bin; no repeated observation weighting. Q interval constraints remain in unchanged native Domain gate. Local improvement decides continuation; full existing gates decide acceptance. Stop if local residual <=1 px at 192px coarse resolution, no identifiable gap, relative improvement <1% after a refinement, or 180 seconds per configuration search budget (native acceptance separate, at most 1 best candidate). Mark an unvalidated best candidate provisional; P2 stays P1.

## Execution checklist

- [x] Verify sources, import baseline and DXY source/camera accounting; preserve full denominator.
- [x] Test adapters: source dedup/HOLDOUT, empty local residual, provisional P2 invariance, embedded sweep/Boolean boundary.
- [x] Run Ip12 first candidate; create FIT-only root/candidate preview.
- [x] Complete quick first round for all 11; commit/push first cohort table.
- [x] At most two short refinement rounds and necessary native/physical checks.
- [x] Freeze all predictions and source/code hashes, then original common-frame HOLDOUT and existing GT evaluation.
- [x] Report status, local errors, lengths/axes, timing and frame-source tables; limited morphology comparison PNG and local HTML.
- [x] Verify output denominators/hash/fallback invariants; commit and actually test incremental push.

Commands are maintained in reproduce.sh as implemented. All new files stay within TASK013 except route registry. Tests focus on scientific boundary invariants, not broad unrelated repository checks.

## Completion notes

Review was a single read-only scientific boundary review, not delegated execution. All 11 sources were exact cached P1 matches. 16 candidates across the cohort, at most three rounds; one accepted configuration. Runtime import recovery and first-preview formatting repairs are engineering work outside reported scientific search seconds. Per-case total search/acceptance timing is in RESULTS.csv. 11 focused tests passed; review-fix audit preserved every saved score. Postfreeze report interpretation is based only on frozen results.
