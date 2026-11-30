"""Post-freeze, fixed-scale shape evaluation against audited original Blender GT."""
from pathlib import Path
import csv
import datetime
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
T8 = T9.parent / 'TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
sys.path.insert(0, str(T8 / 'code'))
import gt008 as oldgt


def same_mesh(a, b):
    return all(np.array_equal(a[k], b[k]) for k in ('V', 'F', 'F_solid'))


def evaluate():
    freeze_path = T9 / 'PREDICTION_FREEZE.json'
    freeze = json.loads(freeze_path.read_text())
    frozen = {str(Path(x['path']).resolve()): x['sha256'] for x in freeze['files']}
    for path, expected in frozen.items():
        oldgt.asset(path, expected)
    if freeze['GT_accessed'] is not False or freeze['parent_freeze_sha256'] != oldgt.sha(T8 / 'PREDICTION_FREEZE.json'):
        raise ValueError('INVALID_009_FREEZE')
    oldgt.verify_freeze(T8)
    manifest = oldgt.read(T8 / 'evidence/GT_MANIFEST.json')
    if manifest['prediction_freeze_sha256'] != freeze['parent_freeze_sha256']:
        raise ValueError('008_GT_MANIFEST_IDENTITY_MISMATCH')
    parent_receipt_path = T8 / 'evidence/GT_EVALUATION_RECEIPT008.json'
    parent_receipt = oldgt.read(parent_receipt_path)
    if (parent_receipt['prediction_freeze_sha256'] != freeze['parent_freeze_sha256']
            or parent_receipt['manifest']['sha256'] != oldgt.sha(T8 / 'evidence/GT_MANIFEST.json')):
        raise ValueError('008_GT_RECEIPT_IDENTITY_MISMATCH')
    verified_scores = {str(Path(x['path']).resolve()): x['sha256']
                       for x in parent_receipt['files']}
    entries = {x['group']: x for x in manifest['entries']}
    evaluate_shape, shape_metrics, load_gt = oldgt._runtime()
    rows = []
    pairs = []
    for expected in freeze['expected']:
        group, configuration = expected['group'], expected['configuration']
        folder = T9 / 'runs/results' / group / configuration
        reference = T8 / 'runs/results' / group / configuration
        result = oldgt.read(folder / 'RESULT.json')
        entry = entries[group]
        score_path = reference / 'GT_SHAPE.json'
        expected_score = verified_scores.get(str(score_path.resolve()))
        if expected_score is None or oldgt.sha(score_path) != expected_score:
            raise ValueError('008_GT_SCORE_RECEIPT_HASH_MISMATCH:' + str(score_path))
        original = oldgt.read(reference / 'GT_SHAPE.json')
        if original['GT_identity'] != entry:
            raise ValueError('GT_IDENTITY_CHANGED')
        for name in ('P0', 'P2'):
            path = folder / (name + '.npz')
            oldgt.asset(path, frozen[str(path.resolve())])
        p0 = dict(np.load(folder / 'P0.npz'))
        final = dict(np.load(folder / 'P2.npz'))
        oldp0 = dict(np.load(reference / 'P0.npz'))
        oldfinal = dict(np.load(reference / 'P2.npz'))
        if not same_mesh(p0, oldp0):
            raise ValueError('DIFFERENT_P0')
        info = dict(group=group, configuration=configuration,
                    prediction_status=result['status'],
                    prediction_freeze_sha256=oldgt.sha(freeze_path),
                    GT_identity=entry, reference008_sha256=oldgt.sha(reference / 'GT_SHAPE.json'),
                    pose_scope='Independent and fixed-P0 SE(3), scale=1; shape only; deployment pose unknown',
                    volume_status='NOT_EVALUABLE_CAP_SEMANTICS', states={}, GT_read=True)
        if not entry['status'].startswith('VERIFIED'):
            info['status'] = 'NO_VERIFIED_3D_GT'
            oldgt.save(folder / 'GT_SHAPE.json', info)
            continue
        oldgt.asset(entry['mesh_path'], entry['sha256'])
        oldgt.asset(entry['original_blend']['path'], entry['original_blend']['sha256'])
        gt = load_gt(entry)
        export = folder / 'GT_ALIGNED.npz'
        np.savez_compressed(export, GT_V_mm=np.asarray(gt['V']),
                            GT_F_material=np.asarray(gt.get('F_material', gt['F'])),
                            coordinate_frame=np.asarray('ORIGINAL_BLENDER_NATIVE_MM'),
                            unit_scale=np.asarray(1.), GT_mesh_sha256=np.asarray(entry['sha256']))
        info['gt_export'] = oldgt.asset(export)
        info['states']['P0'] = original['states']['P0']
        if same_mesh(final, oldfinal):
            info['states']['P2'] = original['states']['P2']
            info['evaluation_mode'] = 'EXACT_008_MESH_SCORE_REUSE'
        else:
            score = evaluate_shape(final, gt, volume_comparable=False,
                                   samples=6000, iterations=60, seed=5005)
            T0 = np.asarray(info['states']['P0']['T'])
            score['fixed_P0'] = dict(T=T0, metrics=shape_metrics(
                final, gt, T0, samples=6000, seed=5005, volume_comparable=False))
            score['local_geometry'] = dict(
                independent=oldgt.local_geometry(final, gt, score['T']),
                fixed_P0=oldgt.local_geometry(final, gt, T0))
            info['states']['P2'] = score
            info['evaluation_mode'] = 'NEW_FROZEN_PREDICTION_EVALUATED'
        info['status'] = 'EVALUATED_ALIGNED_SHAPE'
        oldgt.save(folder / 'GT_SHAPE.json', info)
        for method, states in [('008', original['states']), ('009', info['states'])]:
            view = dict(info, states=states)
            row = oldgt.metric_row(view, 'P2')
            row['method'] = method
            rows.append(row)
        metric = info['states']['P2']['independent']
        before = original['states']['P2']['independent']
        pairs.append(dict(group=group, configuration=configuration,
                          physical_identity=oldgt.physical_identity(group),
                          evaluation_mode=info['evaluation_mode'],
                          independent_mean_008_mm=before['symmetric_mean_mm'],
                          independent_mean_009_mm=metric['symmetric_mean_mm'],
                          independent_P95_008_mm=before['symmetric_p95_mm'],
                          independent_P95_009_mm=metric['symmetric_p95_mm'],
                          fixed_P0_mean_008_mm=original['states']['P2']['fixed_P0']['metrics']['symmetric_mean_mm'],
                          fixed_P0_mean_009_mm=info['states']['P2']['fixed_P0']['metrics']['symmetric_mean_mm'],
                          GT_coverage_008=before['thresholds']['0.5']['GT_coverage'],
                          GT_coverage_009=metric['thresholds']['0.5']['GT_coverage']))
        print('GT009', group, configuration, info['evaluation_mode'],
              metric['symmetric_mean_mm'], flush=True)
    for name, records in [('GT_SHAPE009.csv', rows), ('PAIR008_GT.csv', pairs)]:
        path = T9 / 'evidence' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        keys = sorted(set().union(*(r.keys() for r in records))) if records else []
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    oldgt.verify_freeze(T8)
    for path, expected in frozen.items():
        oldgt.asset(path, expected)
    oldgt.save(T9 / 'evidence/GT_EVALUATION_RECEIPT009.json',
               dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    prediction_freeze_sha256=oldgt.sha(freeze_path),
                    parent_GT_manifest=oldgt.asset(T8 / 'evidence/GT_MANIFEST.json'),
                    parent_GT_score_receipt=oldgt.asset(parent_receipt_path),
                    configuration_denominator=len(freeze['expected']),
                    physical_group_denominator=len({x['group'] for x in freeze['expected']}),
                    evaluated_N=len(pairs), GT_used_for_prediction=False,
                    original_Blender_status='008 verified identities reused; no cap label',
                    files=[oldgt.asset(T9 / 'runs/results' / p['group'] /
                                       p['configuration'] / 'GT_SHAPE.json') for p in pairs],
                    prediction_files_reverified_N=len(frozen)))
    return pairs


if __name__ == '__main__':
    evaluate()
