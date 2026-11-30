"""Observation and proposal ledger. Never opens GT or alters predictions."""
from pathlib import Path
import csv
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import T8, INDEXES, RUNS, b8, digest
from summarize008 import view_summary, scalars


def read(path, default=None):
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else default


def table(name, rows):
    path = T9 / 'evidence' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(key for row in rows for key in row)) or ['status']
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False)
                             if isinstance(value, (dict, list)) else value
                             for key, value in row.items()})
    return path


def proposal_geometry(folder, attempt, parent):
    index = attempt.get('candidate')
    if index is None:
        return dict(geometry_status='NOT_EVALUABLE_NO_CANDIDATE')
    base = folder / 'growth' / ('CANDIDATE_' + str(index))
    if attempt.get('method') == 'EMBEDDED_EXACT_BOOLEAN':
        base = base / 'EMBEDDED_BOOLEAN'
    path = base / 'BEFORE_REOPT.npz'
    if not path.exists():
        path = base / 'REJECTED_SHARED.npz'
    if not path.exists():
        return dict(geometry_status='NOT_EVALUABLE_NO_MESH')
    body = dict(np.load(path))
    result = dict(geometry_status='PROPOSED_MESH', candidate_path=str(path),
                  proposed_vertices_N=len(body['V']), proposed_material_faces_N=len(body['F']),
                  net_added_material_faces_N=len(body['F']) - len(parent['F']),
                  new_vertices_N=len(body['V']) - len(parent['V']))
    mapping = read(base / 'MAPPING_BEFORE_REOPT.json')
    if mapping:
        result.update(new_connected_material_faces_N=len(mapping['new_material_face_ids']),
                      removed_material_faces_N=len(mapping['removed_material_face_ids']),
                      identity_mapping_method=mapping['method'],
                      inferred_cap_semantics=mapping['cap_semantics'])
    else:
        result.update(new_connected_material_faces_N=int(
            (np.asarray(body['F']) >= len(parent['V'])).any(1).sum()),
            identity_mapping_method='SHARED_RIM_NEW_VERTEX_INCIDENCE_ONLY')
    seed_folder = folder / 'growth/shared_rim' / ('SWEEP_SEED_' + str(index // 5))
    alpha = attempt.get('alpha')
    sweep = seed_folder / ('ALPHA_' + str(alpha).replace('.', 'p') + '_SWEEP.npz')
    if sweep.exists():
        info = dict(np.load(sweep))
        axes = np.asarray(info['axes'])
        result.update(cross_section_semiaxis_min_mm=axes.min(0).tolist(),
                      cross_section_semiaxis_max_mm=axes.max(0).tolist(),
                      centerline_polygon_length_mm=float(np.linalg.norm(np.diff(info['centerline'], axis=0), axis=1).sum()))
        from lengths import measure
        try:
            length = measure(info['control'], parent)
            result.update(exposed_length_mm=length['exposed_stalk_length_mm'],
                          embedded_length_mm=length['embedded_length_mm'],
                          exposed_length_status='EVALUATED_ORIGINAL_BODY')
        except (ValueError, RuntimeError) as exc:
            result.update(exposed_length_mm=None, exposed_length_status='NOT_EVALUABLE:' + str(exc))
    return result


def gate_numbers(folder, attempt, evaluations):
    """Record actual candidate/P0 values beside every view-floor rejection."""
    index = attempt.get('candidate')
    if index is None:
        return {}
    base = folder / 'growth' / ('CANDIDATE_' + str(index))
    if attempt.get('method') == 'EMBEDDED_EXACT_BOOLEAN':
        base = base / 'EMBEDDED_BOOLEAN'
    post = read(base / 'reoptimization/POST_OPTIMIZATION.json')
    if not post:
        return dict(gate_numeric_status='NOT_EVALUABLE_NO_COMPLETED_REOPT')
    values = []
    cfg = b8.CFG['objective008']
    for state, original in [('low', 'P0'), ('native', 'P0_NATIVE')]:
        current = {f['id']: f for f in post[state]['frames']}
        baseline = {f['id']: f for f in evaluations[original]['frames']}
        for reason in attempt.get('reasons', []):
            view = reason.split(':', 1)[0]
            if view not in current or view not in baseline:
                continue
            a, b = baseline[view], current[view]
            values.append(dict(domain=state, view=view, reason=reason,
                               P0_IoU=a['IoU'], candidate_IoU=b['IoU'],
                               IoU_drop=a['IoU'] - b['IoU'],
                               reliable_IoU_drop_max=cfg['reliable_iou_drop'],
                               worst_IoU_drop_max=cfg['worst_iou_drop'],
                               P0_boundary_px=a['Boundary_MAE_px'],
                               candidate_boundary_px=b['Boundary_MAE_px'],
                               boundary_increase_px=b['Boundary_MAE_px'] - a['Boundary_MAE_px'],
                               reliable_boundary_increase_max_px=cfg['reliable_boundary_increase_px'],
                               worst_boundary_increase_max_px=cfg['worst_boundary_increase_px']))
    return dict(gate_numeric_status='EVALUATED', gate_numeric_values=values,
                post_low_objective=post['low']['objective'],
                post_native_objective=post['native']['objective'],
                post_physical_summary=post.get('checks', {}).get('physical'))


def summarize():
    main, views, candidates, failures, cache = [], [], [], [], []
    for index in INDEXES:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        identity = dict(index=index, group=item['group'], configuration=item['configuration'])
        result = read(folder / 'RESULT.json')
        if result is None:
            failure = read(folder / 'FAILURE.json')
            row = dict(identity, status='RUN_FAILURE' if failure else 'NOT_COMPLETED', failure=failure)
            main.append(row)
            if failure:
                failures.append(row)
            continue
        growth = read(folder / 'GROWTH.json')
        evs = read(folder / 'EVALUATION.json')
        upstream = result['upstream']
        cache.append(dict(identity, parent_code_key=upstream['parent_code_key'],
                          parent_freeze_sha256=upstream['parent_freeze_sha256'],
                          parent_input_audit_sha256=digest(T8 / 'evidence/INPUT_AUDIT.json'),
                          P0_sha256=upstream['parent_states']['P0']['sha256'],
                          P1_sha256=upstream['parent_states']['P1']['sha256'],
                          P2_008_sha256=upstream['parent_states']['P2']['sha256'],
                          upstream_verifier_status=upstream['source_status'],
                          FIT_N=upstream['source_FIT_N'], HOLDOUT_N=upstream['source_HOLDOUT_N']))
        p1 = dict(np.load(folder / 'P1.npz'))
        final = dict(np.load(folder / 'P2.npz'))
        row = dict(identity, status=result['status'], FIT_N=result['FIT_N'],
                   HOLDOUT_N=result['HOLDOUT_N'], severe_initial_CAD=result['severe_initial_CAD'],
                   P0_objective=result['P0_objective'], P1_objective=result['P1_objective'],
                   P2_objective=result['P2_objective'],
                   same_topology_gain=(result['P0_objective'] - result['P1_objective']) /
                                      max(result['P0_objective'], 1e-12),
                   selected_seed_N=(growth.get('seed_audit') or {}).get('selected_seed_N', 0),
                   proposed_attempt_N=len(growth.get('attempts', [])),
                   actual_post_topology_steps=sum(result['post_optimization_attempts']),
                   accepted_growth=bool(growth['accepted']),
                   added_material_face_N=result['added_material_face_N'],
                   added_vertex_N=result['added_vertex_N'],
                   same_P0_as_008=True,
                   final_differs_from_008=not np.array_equal(final['V'], p1['V']) or
                                          not np.array_equal(final['F'], p1['F']))
        for stage in ('P0_NATIVE', 'P1_NATIVE', 'P2_NATIVE'):
            evaluation = evs[stage]
            row[stage + '_objective'] = evaluation['objective']
            for role in ('FIT', 'HOLDOUT'):
                row.update({stage + '_' + k: v for k, v in view_summary(evaluation, role).items()})
            row[stage + '_anchor_MAE_mm'] = evaluation.get('anchors', {}).get('MAE_mm')
            per = {x['id']: x for x in evaluation.get('per_view', [])}
            for frame in evaluation['frames']:
                sentinel = frame.get('Boundary_MAE_px') == max(frame.get('native_shape', [float('inf')]))
                views.append(dict(identity, stage=stage, boundary_status=(
                    'NOT_EVALUABLE_MISSING_BOUNDARY' if sentinel else 'MEASURED_BOUNDARY_DISTANCE'),
                    **scalars(frame), **{'loss_' + k: v for k, v in
                                       scalars(per.get(frame['id'], {})).items() if k != 'id'}))
        main.append(row)
        for attempt in growth.get('attempts', []):
            seed = attempt.get('seed') or {}
            geometry = proposal_geometry(folder, attempt, p1)
            numeric = gate_numbers(folder, attempt, evs)
            metric = attempt.get('metrics') or {}
            reasons = attempt.get('reasons', [])
            if attempt.get('accepted'):
                attempt_status = 'ACCEPTED'
            elif attempt.get('post_topology_attempted_steps', 0) > 0:
                attempt_status = 'POST_OPTIMIZATION_REJECTED'
            elif attempt.get('status') == 'NOT_RUN_FIXED_BUDGET':
                attempt_status = 'NOT_RUN_FIXED_BUDGET'
            elif 'SELF_INTERSECTION_RETRY_EMBEDDED_BOOLEAN' in reasons:
                attempt_status = 'PRECHECK_SELF_INTERSECTION'
            elif any('ERROR:' in reason for reason in reasons):
                attempt_status = 'ENGINEERING_FAILURE_BEFORE_POSTOPT'
            else:
                attempt_status = 'PRECHECK_REJECTED'
            candidates.append(dict(identity, candidate=attempt.get('candidate'),
                                   method=attempt.get('method'), alpha=attempt.get('alpha'),
                                   status=attempt_status,
                                   accepted=attempt.get('accepted'),
                                   seed_vertex=seed.get('vertex'),
                                   seed_support_views=seed.get('support_views'),
                                   seed_displacement_mm=seed.get('length_mm'),
                                   seed_singular_ratio=seed.get('singular_ratio'),
                                   seed_residual_inconsistency=seed.get('residual_inconsistency'),
                                   actual_post_optimization_steps=attempt.get('post_topology_attempted_steps', 0),
                                   actual_post_optimization_stages=attempt.get('post_topology_stages_N', 0),
                                   objective_after_post_optimization=metric.get('objective'),
                                   reasons=reasons,
                                   **geometry, **numeric))
    for name, records in [('MAIN_RESULTS.csv', main), ('VIEW_RESULTS.csv', views),
                          ('CANDIDATES.csv', candidates), ('FAILURES.csv', failures),
                          ('CACHE_IDENTITIES.csv', cache)]:
        table(name, records)
    return dict(configuration_denominator=len(INDEXES),
                completed_N=sum(r.get('status') not in ('NOT_COMPLETED', 'RUN_FAILURE') for r in main),
                physical_group_denominator=len({r['group'] for r in main}), candidate_rows_N=len(candidates),
                GT_read=False)


if __name__ == '__main__':
    print(json.dumps(summarize(), ensure_ascii=False))
