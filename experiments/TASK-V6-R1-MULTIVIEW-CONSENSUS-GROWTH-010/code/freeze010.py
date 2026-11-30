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
    science_path=T10/'SCIENCE_FREEZE.json'
    science=json.loads(science_path.read_text())
    if science['GT_read'] is not False or science['HOLDOUT_read'] is not False:
        raise ValueError('010_SCIENCE_FREEZE_STATE_INVALID')
    for record in science['files']:
        if sha(record['path'])!=record['sha256']:
            raise ValueError('010_SCIENCE_CODE_OR_PROTOCOL_CHANGED:'+record['path'])
    preflight=json.loads((T10/'evidence/THRESHOLD_PREFLIGHT.json').read_text())
    if science['primary_tau']!=preflight['primary_tau'] or science['cohort_indexes']!=list(INDEXES):
        raise ValueError('010_SCIENCE_THRESHOLD_OR_COHORT_CHANGED')
    source_freeze=root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/PREDICTION_FREEZE.json'
    if science['source_009_freeze_sha256']!=sha(source_freeze):
        raise ValueError('010_SCIENCE_SOURCE_CHANGED')
    correction_path=T10/'evidence/HOLDOUT_DISCLOSURE_CORRECTION.json'
    correction=json.loads(correction_path.read_text())
    if correction['HOLDOUT_loaded'] is not True or correction['HOLDOUT_used_for_selection'] is not False:
        raise ValueError('010_HOLDOUT_DISCLOSURE_NOT_CORRECTED')
    for record in correction['files']:
        if sha(record['path'])!=record['after_sha256']:
            raise ValueError('010_CORRECTED_RECEIPT_CHANGED:'+record['path'])
    fcl_path=T10/'evidence/FCL_CONTACT_AUDIT.json'
    fcl=json.loads(fcl_path.read_text())
    if len(fcl['cases'])!=4 or any(x['status']=='HARD_FCL_CONTACT_CHANGE' for x in fcl['cases']):
        raise ValueError('010_ACCEPTED_NEW_FCL_CONTACT')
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
        fcl_case=next(x for x in fcl['cases'] if x['index']==index)
        if (growth.get('selected_candidate') is not None) != (fcl_case['status']=='PASS'):
            raise ValueError('010_FCL_SELECTION_STATUS_MISMATCH')
        for proposal in folder.glob('candidate_*/reoptimize/history.json'):
            if not (proposal.parent/'FINAL.npz').exists():
                continue
            dimensions=proposal.parents[1]/'POST_TOPOLOGY_DIMENSIONS.json'
            if not dimensions.exists() or len(json.loads(dimensions.read_text())['steps'])!=len(json.loads(proposal.read_text())):
                raise ValueError('POST_TOPOLOGY_DIMENSIONS_MISSING:'+str(proposal))
        for state in ('P0', 'P1'):
            upstream = json.loads((folder/'UPSTREAM.json').read_text())
            if sha(folder/(state+'.npz')) != upstream['parent_states'][state]['sha256']:
                raise ValueError('PARENT_STATE_CHANGED')
        rows.append(dict(index=index, group=item['group'], configuration=item['configuration'],
                         status=result['status'], added_material_face_N=result['added_material_face_N']))
        paths.extend(p for p in folder.rglob('*') if p.is_file())
    if len(rows)!=4 or len({x['group'] for x in rows})!=3:
        raise ValueError('010_DENOMINATOR_CHANGED')
    paths.extend((T10/'code').glob('*.py'))
    paths.extend([T10/'PROTOCOL.md', T10/'SCIENCE_FREEZE.json',
                  T10/'evidence/THRESHOLD_PREFLIGHT.json',
                  T10/'evidence/SMOKE_FAILURE_BOUNDARY_VERTEX.json',
                  correction_path,fcl_path])
    record = dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  GT_accessed=False, GT_training=False,
                  parent_freeze_sha256=sha(t8/'PREDICTION_FREEZE.json'),
                  source_009_freeze_sha256=sha(root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009/PREDICTION_FREEZE.json'),
                  science_freeze_sha256=sha(science_path),
                  HOLDOUT_loaded=True,HOLDOUT_used_for_selection=False,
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
