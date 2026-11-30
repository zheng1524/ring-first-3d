"""GT/HOLDOUT-blind threshold preflight on pooled FIT and frozen 009 candidates."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np

T10 = Path(__file__).resolve().parents[1]
INDEXES = (4, 3, 2, 1)
ARMS = (.01, .015, .02)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def jsonable(value):
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(x) for x in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def preflight(source_root):
    source_root = Path(source_root).resolve()
    t8 = source_root / 'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    t9 = source_root / 'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    sys.path.insert(0, str(t8 / 'code'))
    import bootstrap008 as b8
    from consensus010 import direction_bins, unit
    from evidence010 import ProjectionEvidence
    freeze = json.loads((t9 / 'PREDICTION_FREEZE.json').read_text())
    frozen = {str(Path(x['path']).resolve()): x['sha256'] for x in freeze['files']}
    if freeze['GT_accessed'] is not False or freeze['configurations_N'] != 7:
        raise ValueError('009_PREDICTION_FREEZE_INVALID')
    deviations = []
    records = []
    for index in INDEXES:
        item = b8.items()[index]
        folder = t9 / 'runs/results' / item['group'] / item['configuration']
        data = b8.load(item)
        p0 = dict(np.load(folder / 'P0.npz'))
        evaluation = json.loads((folder / 'EVALUATION.json').read_text())
        native = evaluation['P1_NATIVE']
        reliable = {x['id'] for x in native['frames']
                    if x['role'] == 'FIT' and x['IoU'] >= .8 and x.get('target_N', 0) > 0}
        center = p0['V'][np.unique(p0['F'])].mean(0)
        axes = [dict(id=f['case']+'/'+f['id'], video=f['case'],
                     axis=unit(f['C'][:3, 3]-center)) for f in data['frames']
                if f['case']+'/'+f['id'] in reliable]
        bins = direction_bins(axes, radius_deg=15.)
        p0stats = {x['id']: x for x in evaluation['P0_NATIVE']['frames']}
        for group in bins:
            values = np.array([p0stats[view]['IoU'] for view in group['views']])
            deviations.extend(abs(values-np.median(values)).tolist())
        case = dict(index=index, group=item['group'], configuration=item['configuration'],
                    reliable_FIT_views_N=len(reliable), direction_bins_N=len(bins),
                    direction_bin_frame_counts=[len(x['views']) for x in bins], candidates=[])
        growth = json.loads((folder / 'GROWTH.json').read_text())
        if growth['status'] == 'SEVERE_INITIAL_CAD':
            records.append(case)
            continue
        if not any(a.get('post_topology_attempted_steps', 0) >= 8
                   for a in growth['attempts']):
            records.append(case)
            continue
        low = ProjectionEvidence(data, p0, native, long_side=192)
        full = ProjectionEvidence(data, p0, native, long_side=None)
        for attempt in growth['attempts']:
            if attempt.get('post_topology_attempted_steps', 0) < 8:
                continue
            base = folder / 'growth' / ('CANDIDATE_' + str(attempt['candidate']))
            shared = next((x for x in growth['attempts'] if x['candidate'] == attempt['candidate']
                           and x.get('seed')), None)
            if attempt['method'] == 'EMBEDDED_EXACT_BOOLEAN':
                base /= 'EMBEDDED_BOOLEAN'
            path = base / 'AFTER_REOPT.npz'
            mapping_path = base / 'MAPPING_AFTER_REOPT.json'
            expected = frozen.get(str(path.resolve()))
            if expected is None or sha(path) != expected:
                raise ValueError('009_CANDIDATE_NOT_FROZEN:' + str(path))
            body = dict(np.load(path))
            mapping = json.loads(mapping_path.read_text())
            support = shared['seed']['support_views'] if shared else []
            candidate = dict(candidate=attempt['candidate'], method=attempt['method'],
                             source_path=str(path), source_sha256=expected,
                             original_reasons=attempt['reasons'],
                             source_post_topology_steps=attempt['post_topology_attempted_steps'],
                             low=low.evaluate(body, mapping['new_material_face_ids'], support),
                             native=full.evaluate(body, mapping['new_material_face_ids'], support))
            candidate['sensitivity'] = {str(tau): full.evaluate(
                body, mapping['new_material_face_ids'], support, tau=tau)['status']
                for tau in ARMS}
            case['candidates'].append(candidate)
        records.append(case)
        print('PREFLIGHT010', index, len(case['candidates']), flush=True)
    pooled = float(np.median(deviations))
    target = 2.5*pooled
    primary = min(ARMS, key=lambda value: (abs(value-target), value))
    report = dict(source_009_freeze_sha256=sha(t9 / 'PREDICTION_FREEZE.json'),
                  source_008_freeze_sha256=sha(t8 / 'PREDICTION_FREEZE.json'),
                  source_root=str(source_root), GT_read=False, HOLDOUT_read=False,
                  cohort_indexes=INDEXES, pooled_reliable_FIT_N=len(deviations),
                  pooled_within_direction_IoU_abs_deviation_median=pooled,
                  pooled_p90=float(np.quantile(deviations, .9)),
                  primary_selection_formula='nearest of {0.01,0.015,0.02} to 2.5 x pooled within-bin P0 IoU absolute median deviation; tie chooses narrower',
                  target_tau=target, primary_tau=primary, sensitivity_arms=ARMS,
                  cases=records)
    output = T10 / 'evidence/THRESHOLD_PREFLIGHT.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(jsonable(report), ensure_ascii=False, indent=2) + '\n')
    print('PREFLIGHT010_COMPLETE', primary, pooled, len(records), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', required=True)
    args = parser.parse_args()
    preflight(args.source_root)
