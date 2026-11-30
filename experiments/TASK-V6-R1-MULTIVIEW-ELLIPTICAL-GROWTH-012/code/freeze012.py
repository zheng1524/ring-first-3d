"""Freeze the paired 012 predictions before any HOLDOUT or GT evaluation."""
from pathlib import Path
import argparse
import datetime
import json

import numpy as np

from cohort012 import T12, records, sha, T8_FROZEN, INDEX003
from run012 import folder_for, read, save, source_case, SOURCE_ROOT
import run011


ARMS=('B0','B1','B2')
WORKTREE_ROOT=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace')


def dependency_assets(source_root):
    """Seal the exact active adapters used by 012 against their frozen sources."""
    root=T12.parent;source_root=Path(source_root)
    specs=(
        ('TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007',
         ('sweep007.py','anchors007.py'),
         WORKTREE_ROOT/'TASK-V6-R1-GROWTH-007/experiments/TASK-V6-R1-CONTOUR-SPARSE-HERO-GROWTH-007'),
        ('TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008',
         ('run008.py','objective008.py','gates008.py','topology008.py','bootstrap008.py','search008.py'),
         T8_FROZEN),
        ('TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009',
         ('run009.py',),source_root/'experiments/TASK-V6-R1-RESTORE-EVIDENCE-DRIVEN-GROWTH-009'),
        ('TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010',
         ('run010.py','search010.py','evidence010.py','consensus010.py','audit_fcl010.py'),
         WORKTREE_ROOT/'TASK-V6-R1-CONSENSUS-010/experiments/TASK-V6-R1-MULTIVIEW-CONSENSUS-GROWTH-010'),
        ('TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011',
         ('run011.py','proposal011.py','evidence011.py','gallery011.py'),
         root/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011'),
    )
    assets=[]
    for task,names,frozen in specs:
        active=root/task;manifest=read(frozen/'PREDICTION_FREEZE.json')
        original={str(Path(row['path']).resolve()):row['sha256'] for row in manifest['files']}
        assets.append(frozen/'PREDICTION_FREEZE.json')
        for name in names:
            path=active/'code'/name;reference=frozen/'code'/name
            if sha(path)!=sha(reference):
                raise ValueError('ACTIVE_IMPORTED_DEPENDENCY_DIFFERS_FROM_FROZEN:'+str(path))
            expected=original.get(str(reference.resolve()))
            if expected is not None and sha(reference)!=expected:
                raise ValueError('FROZEN_DEPENDENCY_MANIFEST_HASH_MISMATCH:'+str(reference))
            assets.append(path)
        if task.endswith('-008'):
            for path,reference in ((active/'config.json',frozen/'config.json'),):
                if sha(path)!=sha(reference):raise ValueError('008_REPLAY_CONFIG_DIFFERS_FROM_FROZEN')
                assets.append(path)
    assets.extend((root/'TASK-V6-R1-HERO-BODY-ALTERNATING-PILOT-005/code/context005.py',
                   root/'../src/ring_first_3d/mainline/lineage/experiments/TASK-E4-STRUCTURED-BODY-UPDATE-002/code/bspline_sweep.py'))
    for path in assets:
        if not Path(path).exists():raise ValueError('DEPENDENCY_ASSET_MISSING:'+str(path))
    return assets


def validate_cohort(rows):
    if (len(rows)!=11 or {row['index'] for row in rows}!=set(range(11))
            or len({row['group'] for row in rows})!=8):
        raise ValueError('012_COHORT_CHANGED')
    if any(set(row['arms'])!=set(ARMS) for row in rows):
        raise ValueError('PAIRED_ARMS_MISSING')


def validate_result(result,growth,require_generator=True):
    if result.get('GT_read') is not False or result.get('HOLDOUT_used_for_selection') is not False:
        raise ValueError('GT_OR_HOLDOUT_USED_FOR_SELECTION')
    if growth.get('status')!=result['status']:
        raise ValueError('GROWTH_RESULT_STATUS_MISMATCH')
    selected=growth.get('selected_candidate')
    if result['status']=='ACCEPTED_CONNECTED_GROWTH':
        if selected is None or selected>=len(growth['attempts']):
            raise ValueError('ACCEPTED_WITHOUT_SELECTED_CANDIDATE')
        attempt=growth['attempts'][selected]
        if attempt['status']!='ACCEPTED' or (require_generator and attempt.get('FCL',{}).get('status')!='PASS'):
            raise ValueError('FINAL_FCL_OR_GATE_FAILED')
        if require_generator and attempt.get('generator',{}).get('generator_class')!='BSplineSweep':
            raise ValueError('HISTORICAL_GENERATOR_NOT_PROVEN')
    elif selected is not None:
        raise ValueError('PROVISIONAL_REPLACED_P1')


def same_body(a,b):
    return all(np.array_equal(a[key],b[key]) for key in ('V','F','F_solid'))


def resolved_arm(arm,record,source_receipt):
    folder=folder_for(arm,record['item'])
    link=folder/'BASELINE_LINK.json'
    if link.exists():
        if arm!='B0':raise ValueError('UNEXPECTED_BASELINE_LINK')
        info=read(link)
        if info['same_P1_sha256']!=source_receipt['P1_sha256']:
            raise ValueError('B0_DIFFERENT_P1')
        result_path=Path(info['result_path'])
        p2_path=Path(info['P2_path'])
        if sha(result_path)!=info['result_sha256'] or sha(p2_path)!=info['P2_sha256']:
            raise ValueError('FROZEN_011_BASELINE_CHANGED')
        return result_path.parent,dict(link=info)
    return folder,dict(link=None)


def freeze(source_root=SOURCE_ROOT):
    target=T12/'PREDICTION_FREEZE.json'
    if target.exists():raise FileExistsError('012_ALREADY_FROZEN')
    env=run011.init_source(str(source_root))
    source_011=T12.parent/'TASK-V6-R1-FAST-BROAD-ROOT-GROWTH-011/PREDICTION_FREEZE.json'
    listed=[];files=[T12/'PROTOCOL.md',T12/'IMPLEMENTATION_PLAN.md',INDEX003,
                     T8_FROZEN/'PREDICTION_FREEZE.json',source_011]
    audit=read(T12/'evidence/B0_FCL_AUDIT.json')
    if audit['configurations_N']!=11 or audit['physical_groups_N']!=8 or len(audit['cases'])!=11:
        raise ValueError('B0_FCL_AUDIT_INCOMPLETE')
    b0_fcl={row['index']:row['status'] for row in audit['cases']}
    files.append(T12/'evidence/B0_FCL_AUDIT.json')
    files.extend(sorted((T12/'code').glob('*.py')))
    files.extend(dependency_assets(source_root))
    for record in records():
        source,receipt=source_case(record['index'],env)
        item,_,_,_,p1,_,_=source
        if receipt['index']!=record['index'] or receipt['GT_read'] is not False:
            raise ValueError('SOURCE_RECEIPT_INVALID')
        if sha(receipt['ANCHORS_path'])!=receipt['ANCHORS_sha256']:
            raise ValueError('SOURCE_ANCHORS_CHANGED')
        files.extend([Path(receipt['source_folder'])/name for name in
                      ('P0.npz','P1.npz','SCREEN.json','COMPLETE.json','ANCHORS.json')])
        arms={}
        for arm in ARMS:
            folder,link=resolved_arm(arm,record,receipt)
            result=read(folder/'RESULT.json');growth=read(folder/'GROWTH.json')
            if result['group']!=item['group'] or result['configuration']!=item['configuration']:
                raise ValueError('ARM_SOURCE_IDENTITY_CHANGED')
            if arm!='B0' and result.get('arm')!=arm:
                raise ValueError('ARM_LABEL_CHANGED')
            if arm=='B2' and receipt['screen_decision']!='SEVERE_INITIAL_RING_CAD':
                progress=read(folder/'B_PROGRESS.json')
                if (result.get('ANCHORS_sha256')!=receipt['ANCHORS_sha256'] or
                        progress.get('ANCHORS_sha256')!=receipt['ANCHORS_sha256']):
                    raise ValueError('B2_CONSUMED_ANCHORS_NOT_FROZEN')
            if sha(folder/'P2.npz')!=result['P2_sha256']:
                raise ValueError('P2_HASH_CHANGED')
            if arm=='B0' and link['link'] is None and sha(folder/'P1.npz')!=receipt['P1_sha256']:
                raise ValueError('B0_DIFFERENT_P1')
            validate_result(result,growth,require_generator=(arm!='B0'))
            if arm=='B0' and result['status']=='ACCEPTED_CONNECTED_GROWTH' and b0_fcl[record['index']]!='PASS':
                raise ValueError('B0_ACCEPTED_WITHOUT_FCL_PASS')
            if result['status']!='ACCEPTED_CONNECTED_GROWTH':
                if not same_body(dict(np.load(folder/'P2.npz')),p1):
                    raise ValueError('UNACCEPTED_P2_REPLACED_P1')
            arms[arm]=dict(status=result['status'],P2_sha256=result['P2_sha256'],
                           elapsed_seconds=result['elapsed_seconds'],result_path=str((folder/'RESULT.json').resolve()),
                           source_P1_sha256=receipt['P1_sha256'],baseline_link=link['link'])
            files.extend((folder/'RESULT.json',folder/'GROWTH.json',folder/'P2.npz'))
            if link['link'] is not None:files.append(folder_for('B0',item)/'BASELINE_LINK.json')
        listed.append(dict(index=record['index'],group=item['group'],configuration=item['configuration'],
                           source_kind=record['source_kind'],SCREEN=receipt['screen_decision'],
                           coordinate_status=receipt['coordinate_status'],
                           source_folder=receipt['source_folder'],
                           P1_sha256=receipt['P1_sha256'],arms=arms))
    validate_cohort(listed)
    for part in ('runs/source','runs/common','runs/arms'):
        files.extend(path for path in (T12/part).rglob('*') if path.is_file())
    all_files=[]
    for path in sorted(set(Path(p).resolve() for p in files)):
        all_files.append(dict(path=str(path),sha256=sha(path),bytes=path.stat().st_size))
    freeze_record=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       GT_accessed=False,GT_training=False,HOLDOUT_used_for_selection=False,
                       source_003_index_sha256=sha(INDEX003),
                       source_008_freeze_sha256=sha(T8_FROZEN/'PREDICTION_FREEZE.json'),
                       source_011_freeze_sha256=sha(source_011),
                       configurations_N=11,physical_groups_N=8,arms=list(ARMS),expected=listed,
                       files=all_files)
    save(target,freeze_record)
    print('012_FROZEN',sha(target),len(all_files),flush=True)
    return freeze_record


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source-root',default=str(SOURCE_ROOT))
    freeze(parser.parse_args().source_root)
