import numpy as np
import trimesh

from evidence011 import assess_growth, measure_exposure


def test_p1_baseline_cannot_credit_old_p0_to_p1_gain():
    from consensus010 import frame_change
    p1 = np.array([[0, 1], [0, 0]], bool)
    target = np.array([[1, 1], [0, 0]], bool)
    row = frame_change('v', 'video', p1, p1, target,
                       np.ones_like(target), np.zeros_like(target))
    assert row['FN_recovered'] == 0
    assert row['FP_added'] == 0
    assert row['net_fraction'] == 0


def test_growth_requires_independent_positive_new_face_bins():
    risk = dict(video_balanced_net_fraction=.01,
                direction_bins=[dict(bin=0, video='v', axis=[1, 0, 0],
                                     views=['a'], weight=.5, net_fraction=.02,
                                     seed_support_views=['a']),
                                dict(bin=1, video='v', axis=[0, 1, 0],
                                     views=['b'], weight=.5, net_fraction=.01,
                                     seed_support_views=['b'])],
                frames=[dict(id='a', new_face_FN_recovered=4,
                             fp_increase_fraction=.01),
                        dict(id='b', new_face_FN_recovered=3,
                             fp_increase_fraction=.01)])
    assert assess_growth(risk)['status'] == 'COARSE_MULTIDIRECTION_PASS'
    risk['frames'][1]['new_face_FN_recovered'] = 0
    assert assess_growth(risk)['status'] == 'PROVISIONAL'


def test_exposed_length_uses_first_exit_from_original_sdf():
    mesh = trimesh.creation.icosphere(subdivisions=2, radius=1.)
    body = dict(V=np.asarray(mesh.vertices), F_solid=np.asarray(mesh.faces))
    control = np.array([[0., 0, 0], [.5, 0, 0],
                        [1., 0, 0], [1.5, 0, 0], [2., 0, 0]])
    result = measure_exposure(control, body)
    assert result['status'] == 'EVALUATED_UNIQUE_FIRST_EXIT'
    assert .9 < result['exposed_stalk_length_mm'] < 1.2
