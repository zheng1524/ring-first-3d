"""Freeze all four GT-blind pilot predictions and their source identities."""
from pathlib import Path
import argparse
import datetime
import json

import numpy as np

from run011 import T11,init_source,source,sha

INDEXES=(3,4,2,1)
SCIENCE_CODE=('proposal011.py','evidence011.py','run011.py',
              'audit011.py','gallery011.py','freeze011.py')


def validate_cohort(rows):
    if len(rows)!=4 or {x['index'] for x in rows}!={1,2,3,4}:
        raise ValueError('011_COHORT_CHANGED')
    if len({x['group'] for x in rows})!=3:
        raise ValueError('011_PHYSICAL_GROUP_DENOMINATOR_CHANGED')


def freeze(source_root):
    target=T11/'PREDICTION_FREEZE.json'
    if target.exists():
        raise FileExistsError('011_ALREADY_FROZEN')
    env=init_source(source_root)
    root=Path(source_root).resolve()
    t8=root/'experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
    t9=root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'
    t10=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-CONSENSUS-010')/'experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010'
    audit=json.loads((T11/'evidence/FCL_CONTACT_AUDIT.json').read_text())
    if audit['status']!='PASS' or len(audit['cases'])!=4:
        raise ValueError('011_FCL_AUDIT_NOT_PASS')
    rows=[];paths=[]
    for index in INDEXES:
        item,_,_,_,p1,upstream,_=source(index,env)
        folder=T11/'runs/results'/item['group']/item['configuration']
        result=json.loads((folder/'RESULT.json').read_text())
        complete=json.loads((folder/'COMPLETE.json').read_text())
        growth=json.loads((folder/'GROWTH.json').read_text())
        p2=folder/'P2.npz'
        if (result['P2_sha256']!=sha(p2) or complete['P2_sha256']!=sha(p2)
                or result['status']!=growth['status']
                or result['GT_read'] is not False
                or result['HOLDOUT_used_for_selection'] is not False):
            raise ValueError('011_PREDICTION_OR_STATE_CHANGED:'+str(folder))
        if result['status']!='ACCEPTED_CONNECTED_GROWTH':
            body=dict(np.load(p2))
            if any(not np.array_equal(body[key],p1[key]) for key in ('V','F','F_solid')):
                raise ValueError('011_PROVISIONAL_REPLACED_P1')
        fcl=next(x for x in audit['cases'] if x['index']==index)
        if (result['status']=='ACCEPTED_CONNECTED_GROWTH')!=(fcl['status']=='PASS'):
            raise ValueError('011_ACCEPTANCE_FCL_MISMATCH')
        if sha(folder/'P1.npz')!=upstream['parent_states']['P1']['sha256']:
            raise ValueError('011_PARENT_P1_HASH_CHANGED')
        rows.append(dict(index=index,group=item['group'],configuration=item['configuration'],
                         status=result['status'],P2_sha256=sha(p2),
                         elapsed_seconds=result['elapsed_seconds']))
        paths.extend(p for p in folder.rglob('*') if p.is_file())
    validate_cohort(rows)
    paths.extend(T11/'code'/name for name in SCIENCE_CODE)
    paths.extend([T11/'PROTOCOL.md',T11/'evidence/FCL_CONTACT_AUDIT.json',
                  T11/'evidence/ENGINEERING_FAILURE_R9_CONTRACT.json',
                  T11/'evidence/ENGINEERING_FAILURE_R9_COMPLETE.json',
                  T11/'evidence/INVALID_FREEZE_SCHEMA.json'])
    record=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                GT_accessed=False,GT_training=False,
                HOLDOUT_used_for_selection=False,
                source_008_freeze_sha256=sha(t8/'PREDICTION_FREEZE.json'),
                parent_freeze_sha256=sha(t8/'PREDICTION_FREEZE.json'),
                source_009_freeze_sha256=sha(t9/'PREDICTION_FREEZE.json'),
                source_010_freeze_sha256=sha(t10/'PREDICTION_FREEZE.json'),
                configurations_N=4,physical_groups_N=3,expected=rows,
                files=[dict(path=str(path.resolve()),sha256=sha(path),bytes=path.stat().st_size)
                       for path in sorted(set(paths))])
    target.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print('011_FROZEN',sha(target),len(record['files']),flush=True)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    freeze(p.parse_args().source_root)
