"""Fixed 012 cohort and source verification; case names only schedule inputs."""
from pathlib import Path
import hashlib
import json

import numpy as np


T12=Path(__file__).resolve().parents[1]
EXPERIMENTS=T12.parent
INDEX003=EXPERIMENTS/'TASK-V6-R1-BASE-FIRST-HERO-ALIGNMENT-003/ALIGNED_INITIALIZATION_INDEX.json'
T8_LOCAL=EXPERIMENTS/'TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008'
T8_FROZEN=Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ADAPTIVE-008/experiments/TASK-V6-R1-ADAPTIVE-CONTOUR-GEOMETRY-008')
REPLAY_ROOT=T8_LOCAL/'runs/replay012'

TARGETS=(
    ('GP_Ip_12.0mm_closed_R10_single_refY','005'),
    ('GP_Ip_12.0mm_closed_R10_single_refY','004'),
    ('GP_Ip_10.3mm_closed_R5_single_refY','JOINT'),
    ('GP_IIa_4.5mm_closed_R10_single_refY','JOINT'),
    ('GP_Ip_20.0mm_closed_R10_single_refY','004'),
    ('GP_Ip_20.0mm_closed_R10_single_refY','005'),
    ('GP_Ip_8.8mm_closed_R10_single_refY','JOINT'),
    ('GP_Ip_5.6mm_closed_R10_single_refY','004'),
    ('GP_Ip_5.6mm_closed_R10_single_refY','005'),
    ('GP_Is_4.8mm_closed_R5_single_refY','JOINT'),
    ('GP_IIa_5.2mm_closed_R10_single_refY','004'),
)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):
            h.update(chunk)
    return h.hexdigest()


def physical_group_count(pairs):
    return len({group for group,_ in pairs})


def screen_status(screen,legacy_cad_flag=False):
    """The 003 flag is diagnostic; only 008's common numeric/image SCREEN decides."""
    values=screen.get('per_video')
    if not isinstance(values,dict) or not values:
        raise ValueError('SCREEN_PER_VIDEO_MISSING')
    severe=bool(screen.get('severe'))
    if severe!=any(bool(value) for value in values.values()):
        raise ValueError('SCREEN_AGGREGATION_INCONSISTENT')
    return 'SEVERE_INITIAL_RING_CAD' if severe else 'PASS'


def validate_coordinate_identity(a,b=None):
    """One 003 joint record may share coordinates; separate VIDEO_LOCAL never may."""
    if b is not None:
        if a['group']!=b['group']:
            raise ValueError('DIFFERENT_PHYSICAL_GROUP')
        if a['coordinate_frame']=='VIDEO_LOCAL' or b['coordinate_frame']=='VIDEO_LOCAL':
            return 'SEPARATE_VIDEO_LOCAL'
        if a['coordinate_frame']!=b['coordinate_frame']:
            raise ValueError('COORDINATE_FRAME_MISMATCH')
    item=a
    frame=item['coordinate_frame']
    videos=item['videos']
    if frame=='VIDEO_LOCAL':
        if len(videos)!=1:
            raise ValueError('VIDEO_LOCAL_WITH_MULTIPLE_VIDEOS')
        return 'VIDEO_LOCAL_VERIFIED'
    if not frame.startswith('JOINT_ANCHOR:') or len(videos)<2:
        raise ValueError('UNVERIFIED_JOINT_FRAME')
    if set(item['video_transforms'])!=set(videos):
        raise ValueError('JOINT_TRANSFORM_SET_MISMATCH')
    for transform in item['video_transforms'].values():
        M=np.asarray(transform,float)
        if M.shape!=(4,4) or not np.allclose(M[3],[0,0,0,1]) or not np.allclose(M[:3,:3].T@M[:3,:3],np.eye(3),atol=1e-3):
            raise ValueError('JOINT_NON_RIGID_TRANSFORM')
    return 'JOINT_003_TRANSFORM_VERIFIED'


def records():
    index=json.loads(INDEX003.read_text())
    assert index['configuration_count']==len(index['configs'])
    listed={(item['group'],item['configuration']):item for item in index['configs']}
    existing=json.loads((T8_FROZEN/'CASES.json').read_text())
    original={(item['group'],item['configuration']) for case in existing['cases'] for item in case['configurations']}
    if len(TARGETS)!=11 or physical_group_count(TARGETS)!=8 or len(set(TARGETS))!=11:
        raise ValueError('012_COHORT_DENOMINATOR_CHANGED')
    output=[]
    for index_number,pair in enumerate(TARGETS):
        item=listed.get(pair)
        if item is None:
            raise ValueError('003_TARGET_MISSING:'+repr(pair))
        coordinate=validate_coordinate_identity(item)
        kind='FROZEN_008' if pair in original else 'REPLAY_008'
        folder=(T8_FROZEN/'runs/results' if kind=='FROZEN_008' else REPLAY_ROOT)/pair[0]/pair[1]
        output.append(dict(index=index_number,item=item,source_kind=kind,
                           source_folder=str(folder),coordinate_status=coordinate))
    return output


def verified_case(record,env):
    """Return the 011-compatible source tuple after 003/008 and SCREEN checks."""
    from sweep007 import normalize_body
    from verify_outputs008 import verify_case
    item=record['item'];folder=Path(record['source_folder'])
    run009=env['run009'];b8=run009.b8
    if record['source_kind']=='FROZEN_008':
        frozen=json.loads((T8_FROZEN/'PREDICTION_FREEZE.json').read_text())
        listed={str(Path(row['path']).resolve()):row['sha256'] for row in frozen['files']}
        anchor_path=folder/'ANCHORS.json'
        if listed.get(str(anchor_path.resolve()))!=sha(anchor_path):
            raise ValueError('FROZEN_008_ANCHORS_HASH_CHANGED')
        data,states,upstream=run009.cached_parent(item)
    else:
        complete=json.loads((folder/'COMPLETE.json').read_text())
        if complete['key']!=b8.key008():
            raise ValueError('REPLAY_008_CODE_OR_CONFIG_CHANGED')
        data=b8.load(item)
        check=verify_case(folder,item,data,b8.key008(),b8.CFG)
        if check['status']!='PASS_AVAILABLE_INVARIANTS':
            raise ValueError('REPLAY_008_VERIFICATION_FAILED:'+repr(check['errors']))
        states={name:dict(np.load(folder/(name+'.npz'))) for name in ('P0','P1','P2')}
        upstream=dict(parent_folder=str(folder),parent_code_key=complete['key'],
                      parent_freeze_sha256=sha(T8_FROZEN/'PREDICTION_FREEZE.json'),
                      parent_states={name:dict(path=str(folder/(name+'.npz')),
                                               sha256=sha(folder/(name+'.npz')))
                                     for name in ('P0','P1','P2')},
                      source_status=check['status'],source_FIT_N=check['FIT_N'],
                      source_HOLDOUT_N=check['HOLDOUT_N'],
                      replay_012=True)
    screen=json.loads((folder/'SCREEN.json').read_text())
    decision=screen_status(screen,bool(item.get('review_flags')))
    p0=normalize_body(states['P0']);p1=normalize_body(states['P1'])
    fit=[frame for frame in data['frames'] if frame['role']=='FIT']
    data_fit=dict(data,frames=fit,body=p1)
    parent_native=dict(frames=[dict(id=frame['case']+'/'+frame['id'],
                                    role='FIT',IoU=1.,target_N=1) for frame in fit])
    receipt=dict(index=record['index'],group=item['group'],configuration=item['configuration'],
                 source_kind=record['source_kind'],source_folder=str(folder),
                 source_003_index_sha256=sha(INDEX003),source_008_freeze_sha256=sha(T8_FROZEN/'PREDICTION_FREEZE.json'),
                 source_003_result_sha256=item['result']['sha256'],
                 source_003_review_flags=item.get('review_flags',[]),
                 ANCHORS_path=str(folder/'ANCHORS.json'),ANCHORS_sha256=sha(folder/'ANCHORS.json'),
                 P0_sha256=sha(folder/'P0.npz'),P1_sha256=sha(folder/'P1.npz'),
                 source_008_code_key=upstream['parent_code_key'],SCREEN=screen,
                 screen_decision=decision,coordinate_status=record['coordinate_status'],
                 coordinate_frame=item['coordinate_frame'],FIT_N=len(fit),
                 HOLDOUT_N=len(data['frames'])-len(fit),HOLDOUT_used_for_selection=False,GT_read=False)
    return (item,data,data_fit,p0,p1,upstream,parent_native),receipt
