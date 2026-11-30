"""Freeze four GT-blind predictions, decisions and scientific protocol."""
from pathlib import Path
import datetime
import json
import sys

from calibrate010 import sha

T10 = Path(__file__).resolve().parents[1]
INDEXES = (4, 3, 2, 1)


def freeze(source_root):
    target = T10/'PREDICTION_FREEZE.json'
    if target.exists():
        raise FileExistsError('010_ALREADY_FROZEN')
    root = Path(source_root).resolve()
    t8 = root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    sys.path.insert(0, str(t8/'code'))
    import bootstrap008 as b8
    rows, paths = [], []
    for index in INDEXES:
        item = b8.items()[index]
        folder = T10/'runs/results'/item['group']/item['configuration']
        result = json.loads((folder/'RESULT.json').read_text())
        complete = json.loads((folder/'COMPLETE.json').read_text())
        growth = json.loads((folder/'GROWTH.json').read_text())
        if result['GT_read'] is not False or complete['P2_sha256'] != sha(folder/'P2.npz'):
            raise ValueError('UNFROZEN_OR_GT_TOUCHED_RESULT')
        if result['status'] != growth['status']:
            raise ValueError('GROWTH_RESULT_STATUS_MISMATCH')
        for state in ('P0', 'P1'):
            upstream = json.loads((folder/'UPSTREAM.json').read_text())
            if sha(folder/(state+'.npz')) != upstream['parent_states'][state]['sha256']:
                raise ValueError('PARENT_STATE_CHANGED')
        rows.append(dict(index=index, group=item['group'], configuration=item['configuration'],
                         status=result['status'], added_material_face_N=result['added_material_face_N']))
        for pattern in ('P0.npz','P1.npz','P2.npz','UPSTREAM.json','SEEDS.json',
                        'GROWTH.json','RESULT.json','COMPLETE.json','EVALUATION.json',
                        'root_*/INITIAL_GRID.json','root_*/PARAM_*/PARAMETER_HISTORY.json',
                        'root_*/PARAM_*/PARAMETER_RESULT.json',
                        'root_*/PARAM_*/PARAMETER_BODY.npz',
                        'root_*/PARAM_*/SWEEP_PARAMETERS.npz',
                        'candidate_*/RESULT.json','candidate_*/MAPPING.json',
                        'candidate_*/AFTER_REOPT.npz'):
            paths.extend(folder.glob(pattern))
    if len(rows)!=4 or len({x['group'] for x in rows})!=3:
        raise ValueError('010_DENOMINATOR_CHANGED')
    paths.extend((T10/'code').glob('*.py'))
    paths.extend([T10/'PROTOCOL.md', T10/'SCIENCE_FREEZE.json',
                  T10/'evidence/THRESHOLD_PREFLIGHT.json'])
    record = dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  GT_accessed=False, GT_training=False,
                  parent_freeze_sha256=sha(t8/'PREDICTION_FREEZE.json'),
                  source_009_freeze_sha256=sha(root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/PREDICTION_FREEZE.json'),
                  configurations_N=4, physical_groups_N=3, expected=rows,
                  files=[dict(path=str(path.resolve()), sha256=sha(path), bytes=path.stat().st_size)
                         for path in sorted(set(paths))])
    target.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print('FROZEN010', sha(target), len(record['files']), flush=True)
    return record


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    freeze(p.parse_args().source_root)
