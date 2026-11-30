from cohort012 import TARGETS, physical_group_count, screen_status, validate_coordinate_identity


def test_fixed_cohort_has_eight_physical_groups_and_eleven_configurations():
    assert len(TARGETS) == 11
    assert physical_group_count(TARGETS) == 8
    assert len(set(TARGETS)) == 11


def test_video_local_configs_cannot_be_jointly_fitted():
    a = {'group': 'same', 'configuration': '004', 'coordinate_frame': 'VIDEO_LOCAL',
         'videos': ['video_004'], 'video_transforms': {'video_004': [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]}}
    b = dict(a, configuration='005', videos=['video_005'])
    assert validate_coordinate_identity(a, b) == 'SEPARATE_VIDEO_LOCAL'


def test_003_legacy_cad_flag_is_not_a_screen_failure():
    assert screen_status({'per_video': {'v': False}, 'severe': False}, legacy_cad_flag=True) == 'PASS'
    assert screen_status({'per_video': {'v': True}, 'severe': True}, legacy_cad_flag=False) == 'SEVERE_INITIAL_RING_CAD'
