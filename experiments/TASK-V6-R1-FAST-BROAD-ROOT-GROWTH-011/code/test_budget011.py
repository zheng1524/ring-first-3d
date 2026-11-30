import numpy as np

from run011 import select_for_b, select_final_body, init_source, a_only_no_reliable_gap


def test_b_budget_keeps_two_distinct_roots():
    valid = dict(status='EVALUATED_UNIQUE_FIRST_EXIT')
    rows = [dict(root=1, score=5, exposure=valid),
            dict(root=1, score=4, exposure=valid),
            dict(root=2, score=3, exposure=valid),
            dict(root=3, score=2, exposure=valid)]
    assert [x['root'] for x in select_for_b(rows)] == [1, 2]


def test_provisional_never_replaces_p1():
    p1 = dict(V=np.array([[1., 2., 3.]]))
    provisional = dict(V=np.array([[9., 9., 9.]]))
    body, status = select_final_body(p1, [(provisional, 'PROVISIONAL')])
    assert body is p1
    assert status == 'NO_ACCEPTED_GROWTH'


def test_b_selection_uses_cheap_self_intersection_risk_within_root():
    valid = dict(status='EVALUATED_UNIQUE_FIRST_EXIT')
    rows = [dict(root=1, score=.0023, exposure=valid,
                 cheap_physical=dict(self_intersection_pairs_N=10)),
            dict(root=1, score=.0007, exposure=valid,
                 cheap_physical=dict(self_intersection_pairs_N=0)),
            dict(root=2, score=.005, exposure=valid,
                 cheap_physical=dict(self_intersection_pairs_N=1))]
    chosen = select_for_b(rows)
    assert [x['root'] for x in chosen] == [2, 1]
    assert chosen[1]['cheap_physical']['self_intersection_pairs_N'] == 0


def test_source_environment_exposes_physical_gate_contract():
    from pathlib import Path
    old = Path('/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace/TASK-V6-R1-ADAPTIVE-008')
    env = init_source(old)
    assert env['r9'] is env['run009']


def test_a_only_requires_all_candidates_without_positive_direction_or_net():
    weak = [dict(net=-.01, decision=dict(positive_new_face_direction_bins_N=0))]
    assert a_only_no_reliable_gap(weak)
    assert not a_only_no_reliable_gap([dict(net=.001,
                   decision=dict(positive_new_face_direction_bins_N=0))])
