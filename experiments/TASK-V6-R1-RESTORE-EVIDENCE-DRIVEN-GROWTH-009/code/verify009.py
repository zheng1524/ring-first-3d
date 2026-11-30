"""Independent saved-output audit; all declared cases retain failures."""
from pathlib import Path
import json
import sys

import numpy as np

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import T8, INDEXES, RUNS, b8, digest


def exact(a, b, keys):
    return all(k in a and k in b and np.asarray(a[k]).dtype == np.asarray(b[k]).dtype
               and np.asarray(a[k]).shape == np.asarray(b[k]).shape
               and np.array_equal(a[k], b[k]) for k in keys)


def verify():
    rows = []
    for index in INDEXES:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        errors = []
        if not (folder / 'COMPLETE.json').exists():
            rows.append(dict(index=index, group=item['group'], configuration=item['configuration'],
                             status='NOT_COMPLETED', errors=[]))
            continue
        complete = json.loads((folder / 'COMPLETE.json').read_text())
        result = json.loads((folder / 'RESULT.json').read_text())
        growth = json.loads((folder / 'GROWTH.json').read_text())
        upstream = json.loads((folder / 'UPSTREAM.json').read_text())
        states = {name: dict(np.load(folder / (name + '.npz'))) for name in ('P0', 'P1', 'P2')}
        source = Path(upstream['parent_folder'])
        for name in ('P0', 'P1'):
            if digest(folder / (name + '.npz')) != upstream['parent_states'][name]['sha256']:
                errors.append(name + '_CACHE_HASH_CHANGED')
        if digest(folder / 'P2.npz') != complete['final']['sha256']:
            errors.append('P2_COMPLETE_HASH_MISMATCH')
        if upstream['parent_freeze_sha256'] != digest(T8 / 'PREDICTION_FREEZE.json'):
            errors.append('PARENT_FREEZE_CHANGED')
        if not exact(states['P0'], dict(np.load(source / 'P0.npz')),
                     ('V', 'F', 'F_solid', 'b', 'inferred_base_faces')):
            errors.append('P0_SOURCE_CHANGED')
        if not exact(states['P2'], states['P0'], ('b',)):
            errors.append('003_BIAS_CHANGED')
        if result['FIT_N'] != upstream['source_FIT_N'] or result['HOLDOUT_N'] != upstream['source_HOLDOUT_N']:
            errors.append('OBSERVATION_DENOMINATOR_CHANGED')
        if result.get('GT_read') is not False or growth.get('GT_read', False) is not False:
            errors.append('GT_USED_FOR_PREDICTION')
        attempts = growth.get('attempts', [])
        steps = sum(int(a.get('post_topology_attempted_steps', 0)) for a in attempts)
        if steps != sum(result['post_optimization_attempts']):
            errors.append('ACTUAL_STEP_LEDGER_MISMATCH')
        status = growth['status']
        if status in ('NO_VALID_SEED', 'SEVERE_INITIAL_CAD'):
            if attempts or not exact(states['P2'], states['P1'], ('V', 'F', 'F_solid')):
                errors.append('NO_GROWTH_RESULT_CHANGED')
        elif status == 'PROPOSAL_REJECTED':
            if not attempts or growth.get('accepted') or not exact(states['P2'], states['P1'], ('V', 'F', 'F_solid')):
                errors.append('REJECTED_PROPOSAL_STATE_INVALID')
            if not any(a.get('post_topology_attempted_steps', 0) >= 8 and
                       a.get('post_topology_stages_N', 0) >= 4 for a in attempts):
                errors.append('NO_REAL_FULL_POST_TOPOLOGY_PROPOSAL')
        elif status == 'ACCEPTED_GROWTH':
            if not growth.get('accepted') or result['added_material_face_N'] <= 0:
                errors.append('ACCEPTED_GROWTH_NO_MATERIAL')
            if not any(a.get('accepted') and a.get('post_topology_attempted_steps', 0) >= 8
                       and a.get('post_topology_stages_N', 0) >= 4 for a in attempts):
                errors.append('ACCEPTED_GROWTH_NO_FULL_REOPT')
        else:
            errors.append('UNCLASSIFIED_STATUS:' + status)
        ev = json.loads((folder / 'EVALUATION.json').read_text())
        domain = [(f['id'], f['role'], f['weight']) for f in ev['P0_NATIVE']['frames']]
        for state in ('P1_NATIVE', 'P2_NATIVE'):
            if [(f['id'], f['role'], f['weight']) for f in ev[state]['frames']] != domain:
                errors.append('FRAME_DOMAIN_CHANGED:' + state)
        objectives = np.asarray([ev[name]['objective'] for name in
                                 ('P0', 'P1', 'P2', 'P0_NATIVE', 'P1_NATIVE', 'P2_NATIVE')], float)
        if not np.isfinite(objectives).all():
            errors.append('NONFINITE_OBJECTIVE')
        if (folder / 'PHYSICAL_PAIR.json').exists():
            pair = json.loads((folder / 'PHYSICAL_PAIR.json').read_text())
            if status == 'ACCEPTED_GROWTH' and pair['independent014_P2']['reasons']:
                errors.append('ACCEPTED_GROWTH_DENSE014_REASONS')
        rows.append(dict(index=index, group=item['group'], configuration=item['configuration'],
                         status='FAIL' if errors else 'PASS', scientific_status=status,
                         actual_post_topology_steps=steps, errors=errors))
    report = dict(status='FAIL' if any(x['status'] == 'FAIL' for x in rows) else
                  'INCOMPLETE' if any(x['status'] == 'NOT_COMPLETED' for x in rows) else 'PASS',
                  expected_N=len(INDEXES), verified_N=sum(x['status'] == 'PASS' for x in rows),
                  failed_N=sum(x['status'] == 'FAIL' for x in rows),
                  pending_N=sum(x['status'] == 'NOT_COMPLETED' for x in rows),
                  physical_group_denominator=len({x['group'] for x in rows}),
                  GT_read=False, rows=rows)
    path = T9 / 'evidence/OUTPUT_VERIFICATION009.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print('VERIFY009', report['status'], report['verified_N'], report['failed_N'],
          report['pending_N'], flush=True)
    return report


if __name__ == '__main__':
    value = verify()
    raise SystemExit(1 if value['failed_N'] else 2 if value['pending_N'] else 0)
