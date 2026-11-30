"""Freeze all seven GT-blind 009 predictions before original GT access."""
from pathlib import Path
import datetime
import json
import sys

T9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T9 / 'code'))
from run009 import T8, INDEXES, RUNS, b8, digest


def freeze():
    target = T9 / 'PREDICTION_FREEZE.json'
    if target.exists():
        raise FileExistsError('009 predictions already frozen')
    rows, files = [], []
    for index in INDEXES:
        item = b8.items()[index]
        folder = RUNS / item['group'] / item['configuration']
        complete = json.loads((folder / 'COMPLETE.json').read_text())
        result = json.loads((folder / 'RESULT.json').read_text())
        growth = json.loads((folder / 'GROWTH.json').read_text())
        if result['GT_read'] is not False:
            raise ValueError('GT_READ_BEFORE_FREEZE')
        if digest(folder / 'P2.npz') != complete['final']['sha256']:
            raise ValueError('FINAL_HASH_MISMATCH')
        if growth['status'] not in ('NO_VALID_SEED', 'PROPOSAL_REJECTED',
                                    'ACCEPTED_GROWTH', 'SEVERE_INITIAL_CAD'):
            raise ValueError('UNCLASSIFIED_GROWTH_STATUS')
        if growth['status'] == 'ACCEPTED_GROWTH' and not any(
                a.get('accepted') and a.get('post_topology_attempted_steps', 0) >= 8
                for a in growth.get('attempts', [])):
            raise ValueError('GROWTH_WITHOUT_REAL_POST_OPTIMIZATION')
        for name in ('P0', 'P1'):
            if digest(folder / (name + '.npz')) != result['upstream']['parent_states'][name]['sha256']:
                raise ValueError('UPSTREAM_STATE_CHANGED:' + name)
        rows.append(dict(index=index, group=item['group'], configuration=item['configuration'],
                         status=growth['status'], FIT_N=result['FIT_N'],
                         HOLDOUT_N=result['HOLDOUT_N'],
                         added_material_face_N=result['added_material_face_N']))
        files.extend(p for p in folder.rglob('*') if p.is_file())
    files.extend(T9 / 'code' / name for name in
                 ('run009.py', 'growth009.py', 'graph_patch009.py', 'freeze009.py'))
    files.append(T9 / 'config.json')
    physical_groups = {row['group'] for row in rows}
    if len(rows) != 7 or len(physical_groups) != 6:
        raise ValueError('COHORT_DENOMINATOR_CHANGED')
    record = dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  GT_accessed=False, GT_training=False, parent_freeze_sha256=digest(T8 / 'PREDICTION_FREEZE.json'),
                  physical_groups_N=len(physical_groups), configurations_N=len(rows), expected=rows,
                  files=[dict(path=str(p.resolve()), sha256=digest(p), bytes=p.stat().st_size)
                         for p in sorted(set(files))])
    target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    print('FROZEN009', digest(target), len(record['files']), flush=True)


if __name__ == '__main__':
    freeze()
