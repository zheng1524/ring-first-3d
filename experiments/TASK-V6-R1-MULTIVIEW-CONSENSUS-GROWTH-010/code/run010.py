"""010 GT-blind composition of frozen 009 inputs and historical growth kernels."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback

import numpy as np
import torch

T10 = Path(__file__).resolve().parents[1]
INDEXES = (4, 3, 2, 1)
from calibrate010 import preflight, sha
from evidence010 import ProjectionEvidence
from search010 import initial_grid, initialize_model, describe, optimize_parameters
from physical010 import repair_fixed_probes


def save(path, value):
    from sweep007 import _json
    path = Path(path).resolve()
    if T10 not in path.parents:
        raise ValueError('010_OUTPUT_BOUNDARY')
    path.parent.mkdir(parents=True, exist_ok=True)
    _json(path, value)


def init_source(source_root):
    root = Path(source_root).resolve()
    t9 = root / 'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    t8 = root / 'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    for folder in (t8 / 'code', t9 / 'code'):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import run009 as r9
    import audit_probe009
    import sweep007
    import topology008
    import search008
    from objective008 import Domain
    from objective005 import Domain as RawDomain
    from anchors007 import select_anchors
    from gates008 import DenseGuard, geometry_gate
    from gates007 import ring_image_gate
    return locals()


def source_receipt(env, item):
    r9 = env['r9']
    data, states, upstream = r9.cached_parent(item)
    folder = r9.RUNS / item['group'] / item['configuration']
    freeze = json.loads((r9.T9 / 'PREDICTION_FREEZE.json').read_text())
    if freeze['GT_accessed'] is not False:
        raise ValueError('009_PREDICTION_FREEZE_GT_STATE_INVALID')
    files = {str(Path(x['path']).resolve()): x['sha256'] for x in freeze['files']}
    def verified(path):
        path = Path(path).resolve()
        if files.get(str(path)) != sha(path):
            raise ValueError('009_UNFROZEN_OR_CHANGED:' + str(path))
        return path
    growth = json.loads(verified(folder / 'GROWTH.json').read_text())
    evaluation = json.loads(verified(folder / 'EVALUATION.json').read_text())
    return data, states, upstream, folder, growth, evaluation, verified


def seeds_from_009(growth):
    seeds = []
    for row in growth['attempts']:
        seed = row.get('seed')
        if seed and not any(seed['vertex'] == old['vertex'] for old in seeds):
            seeds.append(seed)
    return seeds[:2]


def candidate_sources(growth, folder, verified):
    sources = []
    seeds = {x['candidate']: x.get('seed') for x in growth['attempts'] if x.get('seed')}
    for row in growth['attempts']:
        if row.get('post_topology_attempted_steps', 0) < 8:
            continue
        base = folder / 'growth' / ('CANDIDATE_' + str(row['candidate']))
        if row['method'] == 'EMBEDDED_EXACT_BOOLEAN':
            base /= 'EMBEDDED_BOOLEAN'
        path = verified(base / 'AFTER_REOPT.npz')
        verified(base / 'MAPPING_AFTER_REOPT.json')
        sources.append(dict(label='009_' + str(row['candidate']) + '_' + row['method'],
                            body=dict(np.load(path)),
                            mapping=json.loads((base / 'MAPPING_AFTER_REOPT.json').read_text()),
                            seed=seeds.get(row['candidate']), source_sha256=sha(path),
                            original_reasons=row['reasons'], original_steps=row['post_topology_attempted_steps']))
    return sources


def physical(data, p0, p1, candidate, acc, env):
    r8 = env['r9'].r8
    geom = r8.geometry(dict(data, body=candidate), candidate['V'], p0['V'])
    removed = [i for i, f in enumerate(p1['F']) if tuple(f) not in {tuple(x) for x in candidate['F']}]
    geometry_ok, geometry_reasons = env['geometry_gate'](
        geom, acc.g, acc.g0, candidate, p1, removed, initialbody=p0)
    dense, _ = acc.dense.inspect(candidate)
    images = r8.image_ring(candidate['V'], candidate['F_solid'], data['frames'], data['video_cads'])
    ring_reasons = env['ring_image_gate'](images, acc.im)
    pairs = env['topology008']._self_pairs(candidate)
    trust = float(np.linalg.norm(candidate['V'][:len(p0['V'])]-p0['V'], axis=1).max())
    trust_reason = [] if trust <= env['r9'].b8.CFG['008']['total_trust_mm']+1e-9 else ['TOTAL_TRUST_MM']
    reasons = sorted(set(geometry_reasons + dense['reasons'] + ring_reasons
                         + (['SELF_INTERSECTION'] if pairs else []) + trust_reason))
    return dict(reasons=reasons, geometry_pass=geometry_ok,
                geometry=env['r9'].r8.geometry_summary(geom), independent014=dense,
                ring_image_reasons=ring_reasons, self_intersection_pairs=pairs,
                old_vertex_max_displacement_mm=trust)


def postopt(data, p0, p1, body, anchors, acc, support, low_evidence, env, out):
    r9, r8 = env['r9'], env['r9'].r8
    cfg = dict(r9.b8.CFG['objective008'], reliable_iou_drop=.03,
               reliable_boundary_increase_px=3., worst_iou_drop=.03,
               worst_boundary_increase_px=3., objective_tolerance=3e-4)
    dm = env['Domain'](dict(data, body=body), anchors, cfg)
    local = r8.Acceptance.__new__(r8.Acceptance)
    local.__dict__ = dict(acc.__dict__)
    local.dm, local.body, local.cache = dm, p1, {}
    local.ev, local.nv = dm.evaluate(body['V']), dm.evaluate(body['V'], native=True)
    local.dense = env['DenseGuard'](data, p0, r9.b8.CFG['008']['CAD_epsilon_mm'])
    local.dense.accept(p1, local.dense.measure(p1))
    dm.contact_constraints = lambda V: local.dense.contacts(V, r9.b8.CFG['008']['trust_mm'])
    dm.on_accept = local.commit
    def gate(V, before, context):
        receipt = local.check(V, before, context)
        if not receipt['reasons']:
            trial = dict(body, V=V)
            new = low_evidence.evaluate(trial, support['new_material_face_ids'], support['views'])
            receipt['checks']['direction'] = new
            if new['status'].startswith('HARD_'):
                receipt['reasons'].append(new['status'])
                local.cache.clear()
        return receipt
    search_cfg = dict(r9.b8.CFG['search008'], steps_per_stage=3)
    with r9.bound_graph_fallback_fix():
        final, history, trials = env['search008'].optimize(
            body, dm, gate, search_cfg, out / 'reoptimize')
    return final, history, len(trials)


def evaluate_final(data, p0, p1, body, anchors, acc, mapping, support, evidence, env):
    r9 = env['r9']
    direction = evidence.evaluate(body, mapping['new_material_face_ids'], support)
    cfg = dict(r9.b8.CFG['objective008'], reliable_iou_drop=.03,
               reliable_boundary_increase_px=3., worst_iou_drop=.03,
               worst_boundary_increase_px=3.)
    dm = env['Domain'](dict(data, body=body), anchors, cfg)
    low = dm.evaluate(body['V'])
    native = dm.evaluate(body['V'], native=True)
    _, low_reasons = dm.accept(low, acc.ev, acc.e0)
    _, native_reasons = dm.accept(native, acc.nv, acc.n0)
    phys = physical(data, p0, p1, body, acc, env)
    reasons = sorted(set(low_reasons + native_reasons + phys['reasons']
                         + ([] if direction['status'] == 'FINAL_CONSENSUS_PASS'
                            else direction['reasons'])))
    return dict(status='ACCEPTED' if not reasons else 'REJECTED', reasons=reasons,
                direction=direction, sensitivity={str(t): evidence.evaluate(
                    body, mapping['new_material_face_ids'], support, tau=t)['status']
                    for t in (.01, .015, .02)},
                low=low, native=native, physical=phys)


def run_case(index, env, smoke=False):
    r9 = env['r9']
    item = r9.b8.items()[index]
    out = T10 / 'runs/results' / item['group'] / item['configuration']
    if (out / 'COMPLETE.json').exists():
        raise FileExistsError('010_RESULT_ALREADY_COMPLETE:' + str(out))
    out.mkdir(parents=True, exist_ok=True)
    start_time = time.monotonic()
    data, states, upstream, folder, growth, source_eval, verified = source_receipt(env, item)
    p0, p1 = states['P0'], env['sweep007'].normalize_body(states['P1'])
    for name in ('P0', 'P1'):
        shutil.copy2(upstream['parent_states'][name]['path'], out/(name+'.npz'))
    save(out / 'UPSTREAM.json', dict(upstream, source_009_growth_sha256=sha(folder/'GROWTH.json'),
                                     source_009_freeze_sha256=sha(r9.T9/'PREDICTION_FREEZE.json')))
    if growth['status'] == 'SEVERE_INITIAL_CAD':
        status, attempts, final = 'SEVERE_INITIAL_CAD', [], p1
    else:
        seeds = seeds_from_009(growth)
        save(out/'SEEDS.json', dict(seeds=seeds, source_009_status=growth['status'],
                                   GT_read=False, HOLDOUT_read=False))
        if not seeds:
            status, attempts, final = 'NO_VALID_SEED', [], p1
        else:
            anchors = env['select_anchors'](env['RawDomain'](data))
            acc = r9.r8.Acceptance(data, env['Domain'](dict(data, body=p1), anchors,
                                                r9.b8.CFG['objective008']), p0, body=p1)
            low_evidence = ProjectionEvidence(data, p0, source_eval['P1_NATIVE'], long_side=192)
            evidence = ProjectionEvidence(data, p0, source_eval['P1_NATIVE'])
            search = []
            for root_index, seed in enumerate(seeds):
                starts = []
                for start in initial_grid(seed):
                    try:
                        model = initialize_model(p1, seed, start)
                        dimensions, candidate, _ = describe(model, p1)
                        mapping = env['sweep007'].mapping_for(model, p1, candidate)
                        risk = low_evidence.evaluate(candidate, mapping['new_material_face_ids'], seed['support_views'])
                        contacts = acc.dense.contacts(candidate['V'], r9.b8.CFG['008']['trust_mm'])
                        score = risk['video_balanced_net_fraction'] - .01*len(contacts['vertex_ids'])/len(candidate['V'])
                        starts.append(dict(start=start, dimensions=dimensions, risk=risk,
                                           active_CAD_contacts_N=len(contacts['vertex_ids']),
                                           score=score, hard=risk['status'].startswith('HARD_')))
                    except Exception as exc:
                        starts.append(dict(start=start, error=repr(exc), hard=True, score=-1e9))
                save(out / ('root_'+str(root_index)) / 'INITIAL_GRID.json', starts)
                valid = [row for row in starts if not row['hard']]
                long = [row for row in valid if row['start']['length_factor'] == 2.]
                chosen = sorted(long, key=lambda x: -x['score'])[:1]
                chosen += [x for x in sorted(valid, key=lambda x: -x['score']) if x not in chosen][:1]
                for rank, row in enumerate(chosen):
                    start = row['start']
                    model = initialize_model(p1, seed, start)
                    _, template, _ = describe(model, p1)
                    dm = env['Domain'](dict(data, body=template), anchors, r9.b8.CFG['objective008'])
                    target = out / ('root_'+str(root_index)) / ('PARAM_'+str(rank))
                    try:
                        body, result, _ = optimize_parameters(model, p1, dm,
                            lambda V: acc.dense.contacts(V, r9.b8.CFG['008']['trust_mm']),
                            low_evidence, seed['support_views'], target)
                        mapping = env['sweep007'].mapping_for(model, p1, body)
                        search.append(dict(label='NEW_ROOT_'+str(root_index)+'_'+str(rank),
                                           body=body, mapping=mapping, seed=seed,
                                           parameter=result, parameter_folder=str(target),
                                           source_sha256=None,
                                           original_reasons=[], original_steps=0))
                    except Exception as exc:
                        save(target / 'FAILURE.json', dict(status='PARAMETER_FAILURE', error=repr(exc),
                                                           traceback=traceback.format_exc()))
            if smoke:
                save(out/'SMOKE.json', dict(status='SMOKE_COMPLETE', roots_N=len(seeds),
                                            new_parameter_candidates_N=len(search),
                                            elapsed_seconds=time.monotonic()-start_time))
                return
            long_candidates = [x for x in search if x['parameter']['centerline_length_mm'] >=
                               1.5*x['seed']['length_mm']]
            new = sorted(long_candidates, key=lambda x: -x['parameter']['direction']['video_balanced_net_fraction'])[:1]
            if not new and search:
                new = [max(search, key=lambda x: x['parameter']['direction']['video_balanced_net_fraction'])]
            historical = candidate_sources(growth, folder, verified)[:2]
            candidate_set = new + historical
            if len(candidate_set) < 3:
                taken = {x['label'] for x in candidate_set}
                candidate_set += [x for x in search if x['label'] not in taken][:3-len(candidate_set)]
            attempts = []
            accepted = []
            for number, proposal in enumerate(candidate_set[:3]):
                target = out / ('candidate_'+str(number))
                target.mkdir(parents=True, exist_ok=True)
                body, mapping = proposal['body'], proposal['mapping']
                seed = proposal['seed'] or dict(support_views=[])
                support = dict(views=seed['support_views'],
                               new_material_face_ids=mapping['new_material_face_ids'])
                receipt = dict(label=proposal['label'], source_sha256=proposal['source_sha256'],
                               source_post_topology_steps=proposal['original_steps'],
                               original_reasons=proposal['original_reasons'],
                               source='FROZEN_009' if proposal['source_sha256'] else '010_NEW',
                               support_views=seed['support_views'], GT_read=False)
                try:
                    if proposal['source_sha256']:
                        repaired, repair = repair_fixed_probes(body, data, p0, p1,
                            acc.g0, acc.g, r9.r8.geometry, env['audit_probe009'].worst_probe,
                            max_corrections=24)
                        body = repaired
                        receipt['probe_repair'] = repair
                    pairs = env['topology008']._self_pairs(body)
                    if pairs:
                        if proposal['source_sha256']:
                            receipt['status'] = 'HARD_PREEXISTING_SELF_INTERSECTION'
                            receipt['reasons'] = ['SELF_INTERSECTION']
                            save(target/'RESULT.json', receipt)
                            attempts.append(receipt)
                            continue
                        embedded_input = target/'embedded_input'
                        embedded_input.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(Path(proposal['parameter_folder'])/'SWEEP_PARAMETERS.npz',
                                     embedded_input/'ALPHA_1p0_SWEEP.npz')
                        boolean_folder = target/'EMBEDDED_BOOLEAN'
                        boolean_folder.mkdir(parents=True, exist_ok=True)
                        body = env['topology008']._embedded(p1,
                            dict(alpha=1., source_folder=str(embedded_input)), boolean_folder)
                        mapping = env['topology008'].mapping(p1, body)
                        support['new_material_face_ids'] = mapping['new_material_face_ids']
                        receipt['method'] = 'EMBEDDED_EXACT_BOOLEAN_AFTER_SHARED_SELF_INTERSECTION'
                        receipt['shared_self_intersection_pairs_N'] = len(pairs)
                        if env['topology008']._self_pairs(body):
                            raise ValueError('BOOLEAN_SELF_INTERSECTION')
                    before = low_evidence.evaluate(body, mapping['new_material_face_ids'], seed['support_views'])
                    receipt['pre_direction'] = before
                    receipt['new_material_face_N'] = len(mapping['new_material_face_ids'])
                    save(target/'MAPPING.json', mapping)
                    if before['status'].startswith('HARD_'):
                        receipt['status'] = 'HARD_DIRECTION_PRECHECK'
                    else:
                        final_body, history, trial_count = postopt(data, p0, p1, body, anchors,
                            acc, support, low_evidence, env, target)
                        receipt.update(actual_post_topology_steps=len(history),
                                       post_topology_stages_N=len({x['stage'] for x in history}),
                                       accepted_post_steps=sum(bool(x['accepted']) for x in history),
                                       trials_N=trial_count)
                        if len(history) < 12 or receipt['post_topology_stages_N'] < 4:
                            receipt['status'] = 'INSUFFICIENT_POST_OPTIMIZATION'
                        else:
                            final_eval = evaluate_final(data, p0, p1, final_body, anchors,
                                acc, mapping, seed['support_views'], evidence, env)
                            receipt['final'] = final_eval
                            receipt['status'] = final_eval['status']
                            np.savez_compressed(target/'AFTER_REOPT.npz', **final_body)
                            if final_eval['status'] == 'ACCEPTED':
                                accepted.append((final_eval['low']['objective'], final_body, number))
                except Exception as exc:
                    receipt.update(status='CANDIDATE_ERROR', error=repr(exc),
                                   traceback=traceback.format_exc())
                save(target/'RESULT.json', receipt)
                attempts.append(receipt)
                print('010_CANDIDATE',index,number,receipt['status'],flush=True)
            if accepted:
                _, final, chosen_index = min(accepted, key=lambda x:x[0])
                status = 'ACCEPTED_CONNECTED_GROWTH'
            else:
                final, chosen_index, status = p1, None, 'NO_ACCEPTED_GROWTH'
            save(out/'GROWTH.json', dict(status=status, attempts=attempts,
                                         selected_candidate=chosen_index,
                                         GT_read=False, HOLDOUT_read=False))
    if not (out/'GROWTH.json').exists():
        save(out/'GROWTH.json', dict(status=status, attempts=attempts,
                                     selected_candidate=None, GT_read=False,
                                     HOLDOUT_read=False))
    np.savez_compressed(out/'P2.npz', **final)
    if status == 'ACCEPTED_CONNECTED_GROWTH':
        final_domain = env['Domain'](dict(data, body=final), anchors,
                                     r9.b8.CFG['objective008'])
        p2_low = final_domain.evaluate(final['V'])
        p2_native = final_domain.evaluate(final['V'], native=True)
    else:
        p2_low, p2_native = source_eval['P1'], source_eval['P1_NATIVE']
    save(out/'EVALUATION.json', dict(P0=source_eval['P0'], P0_NATIVE=source_eval['P0_NATIVE'],
                                     P1=source_eval['P1'], P1_NATIVE=source_eval['P1_NATIVE'],
                                     P2=p2_low, P2_NATIVE=p2_native))
    save(out/'RESULT.json', dict(index=index, group=item['group'], configuration=item['configuration'],
                                 status=status, attempts_N=len(attempts),
                                 added_material_face_N=len(final['F'])-len(p1['F']),
                                 P2_sha256=sha(out/'P2.npz'), GT_read=False,
                                 HOLDOUT_read=False, elapsed_seconds=time.monotonic()-start_time))
    save(out/'COMPLETE.json', dict(status=status, P2_sha256=sha(out/'P2.npz')))
    print('010_DONE',index,status,flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', required=True)
    parser.add_argument('--index', type=int, choices=INDEXES)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    env = init_source(args.source_root)
    for index in (INDEXES if args.index is None else (args.index,)):
        run_case(index, env, args.smoke)


if __name__ == '__main__':
    main()
