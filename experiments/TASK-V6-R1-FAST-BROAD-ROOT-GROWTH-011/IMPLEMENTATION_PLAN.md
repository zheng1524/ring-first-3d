# Fast Broad Root Growth Implementation Plan

> **For agentic workers:** Execute inline with TDD and review checkpoints; no subagent delegation is requested.

**Goal:** Run an 011 pilot that exposes broad, physically measured stalk candidates quickly and records why they pass or fail.

**Architecture:** Keep 008/009/010 and historical kernels read-only. A new task adapter selects broad FIT-supported P1 surface roots, calls the existing spline sweep and 128 px projection, then sends at most two candidates through fixed native/physical gates. Freeze predictions before GT/HOLDOUT scoring and build a compact local gallery.

**Tech Stack:** Python, NumPy, PyTorch, Open3D, trimesh/FCL, existing 007–010 modules.

---

### Task 1: Broad FIT root adapter

**Files:** `code/proposal011.py`, `code/test_proposal011.py`.

- [ ] Write a failing synthetic projection test: a known missing FIT pixel maps to its nearest visible P1 material face, equivalent adjacent roots merge, and an inferred-base vertex is excluded.
- [ ] Run the test and confirm the missing adapter failure.
- [ ] Implement only P1 projection-map reuse, one-ring eligibility, per-root residual/Jacobian aggregation, and spatial deduplication. Record every exclusion.
- [ ] Run the test and existing 007/010 tests.

### Task 2: P1-based A/B evidence and exposed length

**Files:** `code/evidence011.py`, `code/test_evidence011.py`.

- [ ] Write failing tests that an improvement already present in P1 receives zero new gain, new surface FN recovery is recorded, and a synthetic SDF exit yields a positive exposed length while reentry is `NOT_EVALUABLE`.
- [ ] Confirm red; use 010 `ProjectionEvidence` with P1 as parent, historical spline/SDF measurement, and the fixed 011 direction rule.
- [ ] Confirm green and run 008–010 focused tests.

### Task 3: Pilot orchestration and early A visualization

**Files:** `code/run011.py`, `code/gallery011.py`, `code/test_budget011.py`.

- [ ] Write failing budget and stage-state tests: A output survives timeout, B sees only top two, final accepts at most two, and `PROVISIONAL` never replaces P1.
- [ ] Confirm red; implement source identity reuse, 5-root/20-shape A search, early gallery, 35/70/100% parameter continuation, and two final checks.
- [ ] Confirm green; run Ip12/005 A first and inspect its image before B, then Ip12/004; run Ip10.3 only within the stated budget. Record monotonic timings and projection/Boolean counts.

### Task 4: Freeze, independent evaluation, report, delivery

**Files:** `code/freeze011.py`, `code/gt011.py`, `code/summarize011.py`, `TECHNICAL_REPORT.md`, `gallery/index.html`.

- [ ] Write a failing freeze test for missing case/hash and a failing GT test for absent prediction freeze.
- [ ] Confirm red; implement immutable prediction hashes, 009 fixed-scale GT evaluator path adapter, postfreeze HOLDOUT evaluation, concise results and gallery.
- [ ] Confirm green; verify all frozen hashes, common cohort/denominator, failure statuses, report links, tests, and actual push SHA.
- [ ] Stage explicit code, protocol, receipts, small tables and key PNG; commit and push the independent branch. Keep source videos, weights, `.npz` run cache, checkpoints and large trial logs local.
