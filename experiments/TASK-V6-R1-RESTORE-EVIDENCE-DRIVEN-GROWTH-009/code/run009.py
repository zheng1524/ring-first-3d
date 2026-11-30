"""009 route: verified 008 P1 cache -> observed local seed -> existing growth.

All scientific kernels remain in their frozen 007/008 files.  Runtime binding
only changes the output boundary and passes the prechecked seed list into the
existing topology adapter.  GT is never imported here.
"""
from contextlib import contextmanager
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback

import numpy as np

T9 = Path(__file__).resolve().parents[1]
T8 = T9.parent / 'TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
sys.path.insert(0, str(T8 / 'code'))

import bootstrap008 as b8
import run008 as r8
import search008
import sweep007
import topology008
from anchors007 import select_anchors
from objective005 import Domain as RawDomain
from objective008 import Domain
from search008 import optimize
from gates008 import DenseGuard
from growth009 import eligible, select_persistent_seeds
from graph_patch009 import corrected_graph_class, EXPECTED_SHA256 as GRAPH_SOURCE_SHA256

RUNS = T9 / 'runs' / 'results'
INDEXES = (4, 3, 2, 9, 1, 10, 7)
CONFIG = json.loads((T9 / 'config.json').read_text())


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    path = Path(path).resolve()
    if T9 not in path.parents:
        raise ValueError('009_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(b8.c3.clean(value), ensure_ascii=False, indent=2) + '\n')


def cached_parent(item):
    """Reject an arbitrary 008 Body: require same P0, code, freeze and verifier."""
    folder = T8 / 'runs' / 'results' / item['group'] / item['configuration']
    complete = b8.read(folder / 'COMPLETE.json')
    if complete['key'] != b8.key008():
        raise ValueError('008_CODE_OR_CONFIG_IDENTITY_CHANGED')
    freeze = b8.read(T8 / 'PREDICTION_FREEZE.json')
    frozen = {str(Path(x['path']).resolve()): x['sha256'] for x in freeze['files']}
    paths = {name: folder / (name + '.npz') for name in ('P0', 'P1', 'P2')}
    for name, path in paths.items():
        if frozen.get(str(path.resolve())) != digest(path):
            raise ValueError('008_FROZEN_' + name + '_HASH_MISMATCH')
    if complete['final']['sha256'] != digest(paths['P2']):
        raise ValueError('008_COMPLETE_HASH_MISMATCH')
    data = b8.load(item)
    states = {name: dict(np.load(path)) for name, path in paths.items()}
    for name in ('V', 'F', 'F_solid', 'inferred_base_faces'):
        if not np.array_equal(states['P0'][name], data['body'][name]):
            raise ValueError('008_P0_SOURCE_MISMATCH:' + name)
        if not np.array_equal(states['P1'][name], states['P2'][name]):
            raise ValueError('008_P1_NOT_FINAL_SAME_TOPOLOGY:' + name)
    if not np.array_equal(states['P0']['b'], data['bias']) or not np.array_equal(states['P1']['b'], data['bias']):
        raise ValueError('003_BIAS_CHANGED')
    from verify_outputs008 import verify_case
    check = verify_case(folder, item, data, b8.key008(), b8.CFG)
    if check['status'] != 'PASS_AVAILABLE_INVARIANTS':
        raise ValueError('008_OUTPUT_VERIFICATION_FAILED:' + repr(check['errors']))
    return data, states, dict(parent_folder=str(folder), parent_code_key=complete['key'],
                              parent_freeze_sha256=digest(T8 / 'PREDICTION_FREEZE.json'),
                              parent_states={k: dict(path=str(v), sha256=digest(v)) for k, v in paths.items()},
                              source_status=check['status'], source_FIT_N=check['FIT_N'],
                              source_HOLDOUT_N=check['HOLDOUT_N'])


@contextmanager
def bound_existing_growth(seeds, seed_audit, expected_vertices):
    """Bind output and seed inputs; restore frozen modules after the call."""
    old_t8, old_trigger = topology008.T8, topology008.trigger
    old_seeds = sweep007.seed_candidates

    def exact_seeds(dm, V, bias, anchors, control=False, limit=2):
        if not np.array_equal(np.asarray(V), expected_vertices):
            raise ValueError('SEED_BODY_CHANGED_AFTER_PREFLIGHT')
        return seeds[:limit], seed_audit

    topology008.T8 = T9
    topology008.trigger = lambda cfg: eligible(cfg.get('topology_context', {}), seeds)
    sweep007.seed_candidates = exact_seeds
    try:
        yield
    finally:
        topology008.T8, topology008.trigger = old_t8, old_trigger
        sweep007.seed_candidates = old_seeds


@contextmanager
def bound_graph_fallback_fix():
    """Correct only frozen002's inactive vertex neighbor slicing in memory."""
    old = search008._graph_class
    search008._graph_class = corrected_graph_class
    try:
        yield
    finally:
        search008._graph_class = old


def post_optimize(data, initial, parent, anchors, acc, objective_cfg, search_cfg):
    """Adapt the unchanged 008 staged optimizer to a proposed mesh."""
    parent_ev, parent_native = acc.ev, acc.nv

    def callback(tb, folder):
        folder = Path(folder)
        td = Domain(dict(data, body=tb), anchors, objective_cfg)
        local = r8.Acceptance.__new__(r8.Acceptance)
        local.__dict__ = dict(acc.__dict__)
        local.dm, local.body, local.cache = td, parent, {}
        local.ev = td.evaluate(tb['V'])
        local.nv = td.evaluate(tb['V'], native=True)
        local.dense = DenseGuard(data, initial, b8.CFG['008']['CAD_epsilon_mm'])
        local.dense.accept(parent, local.dense.measure(parent))
        td.contact_constraints = lambda V: local.dense.contacts(V, b8.CFG['008']['trust_mm'])
        td.on_accept = local.commit
        cfg = dict(search_cfg, steps_per_stage=b8.CFG['008']['post_boolean_steps_per_stage'])
        with bound_graph_fallback_fix():
            result, history, trials = optimize(tb, td, local.check, cfg, folder / 'reoptimize')
        ev, nv = td.evaluate(result['V']), td.evaluate(result['V'], native=True)
        _, reasons = td.accept(ev, parent_ev, acc.e0)
        _, native_reasons = td.accept(nv, parent_native, acc.n0)
        reasons += native_reasons
        local.ev, local.nv, local.body = parent_ev, parent_native, parent
        local.g, local.im = acc.g, acc.im
        local.dense.accept(parent, local.dense.measure(parent))
        checks = local.check(result['V'], parent['V'], dict(evaluation=ev))
        reasons = sorted(set(reasons + checks['reasons']))
        save(folder / 'POST_OPTIMIZATION.json', dict(history=history, reasons=reasons,
                                                     low=ev, native=nv, checks=checks['checks'],
                                                     candidate_trials_N=len(trials),
                                                     graph_source_sha256=GRAPH_SOURCE_SHA256,
                                                     graph_patch='inactive fallback argsort row slice corrected to neighbor column slice'))
        return dict(body=result, history=history, reasons=reasons,
                    metrics=dict(objective=ev['objective'], low=ev, native=nv),
                    attempted_steps=len(history), stages_N=len({h['stage'] for h in history}))

    return callback


def one(index):
    if index not in INDEXES:
        raise ValueError('INDEX_OUTSIDE_FROZEN_009_COHORT')
    item = b8.items()[index]
    out = RUNS / item['group'] / item['configuration']
    if (out / 'COMPLETE.json').exists():
        raise FileExistsError('009 result already complete; use a new replay directory')
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    data, states, upstream = cached_parent(item)
    for name in states:
        shutil.copy2(Path(upstream['parent_states'][name]['path']), out / (name + '.npz'))
    save(out / 'UPSTREAM.json', upstream)
    initial, parent = states['P0'], states['P1']
    screen = b8.read(Path(upstream['parent_folder']) / 'SCREEN.json')
    source_eval = b8.read(Path(upstream['parent_folder']) / 'EVALUATION.json')
    anchors = select_anchors(RawDomain(data))
    objective_cfg = dict(b8.CFG['objective008'])
    dm = Domain(dict(data, body=parent), anchors, objective_cfg)
    acc = r8.Acceptance(data, dm, initial, body=parent)
    if abs(acc.ev['objective'] - source_eval['P1']['objective']) > 1e-8:
        raise ValueError('CACHED_P1_OBJECTIVE_CHANGED')
    context = dict(same_topology_completed=True,
                   attempted_steps=len(b8.read(Path(upstream['parent_folder']) / 'STAGES.json')),
                   accepted_relative_improvement=(acc.e0['objective'] - acc.ev['objective']) / max(acc.e0['objective'], 1e-12),
                   severe_initial_CAD=bool(screen['severe']))
    if screen['severe']:
        growth = dict(status='SEVERE_INITIAL_CAD', reasons=['SEVERE_INITIAL_CAD'],
                      attempts=[], seed_audit=None, trigger=context, accepted=False)
        final = parent
    else:
        p0_seeds, p0_audit = sweep007.seed_candidates(
            RawDomain(dict(data, body=initial)), initial['V'], data['bias'], anchors)
        p1_seeds, p1_audit = sweep007.seed_candidates(
            RawDomain(dict(data, body=parent)), parent['V'], data['bias'], anchors)
        reliable = {frame['id'].replace('/', ':') for frame in source_eval['P1_NATIVE']['frames']
                    if frame['role'] == 'FIT' and frame['IoU'] >= b8.CFG['objective008']['reliable_iou']}
        seeds, selection = select_persistent_seeds(
            parent['F'], p0_audit, p1_seeds, reliable,
            minimum_views=CONFIG['minimum_reliable_views'],
            minimum_persistent_vertices=CONFIG['minimum_persistent_vertices'])
        audit = dict(P0=p0_audit, P1=p1_audit, selected=selection,
                     reliable_views=sorted(reliable), selected_vertices=[s['vertex'] for s in seeds],
                     P0_selected_vertices=[s['vertex'] for s in p0_seeds],
                     missing_boundary_sentinel_used=False, GT_read=False)
        save(out / 'SEED_AUDIT.json', audit)
        if not eligible(context, seeds)[0]:
            growth = dict(status='NO_VALID_SEED', reasons=eligible(context, seeds)[1],
                          attempts=[], seed_audit=audit, trigger=context, accepted=False)
            final = parent
        else:
            seed_receipt = dict(p1_audit, selected_after_009=selection,
                                selected_seed_N=len(seeds), selected_vertices=[s['vertex'] for s in seeds])
            with bound_existing_growth(seeds, seed_receipt, parent['V']):
                final, growth = topology008.grow(
                    data, parent, anchors, dm, dict(b8.CFG, topology_context=context),
                    out / 'growth', post_optimize(data, initial, parent, anchors, acc,
                                                  objective_cfg, b8.CFG['search008']))
            growth['status'] = 'ACCEPTED_GROWTH' if growth['accepted'] else 'PROPOSAL_REJECTED'
    save(out / 'GROWTH.json', growth)
    np.savez_compressed(out / 'P2.npz', **final)
    final_dm = Domain(dict(data, body=final), anchors, objective_cfg)
    evaluations = dict(P0=acc.e0, P0_NATIVE=acc.n0, P1=acc.ev, P1_NATIVE=acc.nv,
                       P2=final_dm.evaluate(final['V']), P2_NATIVE=final_dm.evaluate(final['V'], native=True))
    save(out / 'EVALUATION.json', evaluations)
    record = dict(index=index, group=item['group'], configuration=item['configuration'],
                  status=growth['status'], GT_read=False, severe_initial_CAD=bool(screen['severe']),
                  FIT_N=upstream['source_FIT_N'], HOLDOUT_N=upstream['source_HOLDOUT_N'],
                  P0_objective=acc.e0['objective'], P1_objective=acc.ev['objective'],
                  P2_objective=evaluations['P2']['objective'],
                  added_material_face_N=len(final['F']) - len(parent['F']),
                  added_vertex_N=len(final['V']) - len(parent['V']),
                  post_optimization_attempts=[a.get('post_topology_attempted_steps', 0)
                                              for a in growth.get('attempts', [])],
                  seconds=time.monotonic() - started, upstream=upstream,
                  original_HERO_moved=False, camera_changed=False, b003_changed=False)
    save(out / 'RESULT.json', record)
    save(out / 'COMPLETE.json', dict(final=dict(path=str(out / 'P2.npz'), sha256=digest(out / 'P2.npz')),
                                     upstream_freeze_sha256=upstream['parent_freeze_sha256']))
    print('DONE009', index, item['group'], item['configuration'], growth['status'], flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int, required=True)
    args = parser.parse_args()
    try:
        one(args.index)
    except Exception as exc:
        item = b8.items()[args.index]
        out = RUNS / item['group'] / item['configuration']
        save(out / 'FAILURE.json', dict(error=repr(exc), traceback=traceback.format_exc()))
        raise


if __name__ == '__main__':
    main()
