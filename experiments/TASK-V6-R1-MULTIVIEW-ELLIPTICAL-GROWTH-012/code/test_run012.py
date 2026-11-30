import numpy as np
import pytest

from run012 import candidate_score, select_final_body, should_hard_stop, ROOT_LIMIT, A_PER_ROOT, perturbation_at, final_pool


def test_missing_hero_does_not_become_zero_residual_reward():
    assert candidate_score(.01,{'status':'NO_TRUSTED_LOCAL_GRADIENT','penalty':None},'B2') == .01
    assert candidate_score(.01,{'status':'TRUSTED_LOCAL_GRADIENT','penalty':.001},'B2') == pytest.approx(.009)
    assert candidate_score(.01,{'status':'TRUSTED_LOCAL_GRADIENT','penalty':.001},'B1') == .01


def test_provisional_cannot_replace_final_p1():
    p1={'V':np.zeros((3,3))};candidate={'V':np.ones((3,3))}
    final,status=select_final_body(p1,[(candidate,'PROVISIONAL')])
    assert final is p1 and status=='NO_ACCEPTED_GROWTH'


def test_severe_initial_screen_stops_all_arms_before_candidates():
    assert should_hard_stop('SEVERE_INITIAL_RING_CAD')
    assert not should_hard_stop('PASS')
    assert ROOT_LIMIT==8 and A_PER_ROOT==3


def test_coordinate_moves_can_accumulate_direction_and_width_on_same_mesh():
    base=dict(length_mm=2.,yaw_deg=0.,pitch_deg=0.,bend_mm=0.,
              axes_mm=[[.4,.5],[.4,.5],[.3,.4]])
    yaw=perturbation_at(base,0)
    joint=perturbation_at(yaw,8)
    assert yaw['yaw_deg']==15.
    assert joint['yaw_deg']==15.
    assert joint['axes_mm'][0][0] != base['axes_mm'][0][0]


def test_b2_final_selection_cannot_use_shared_a_without_hero_rescoring():
    a=[dict(root=0,HERO={'status':'NOT_IN_ARM'})]
    b=[dict(root=0,HERO={'status':'TRUSTED_LOCAL_GRADIENT'})]
    assert final_pool('B1',a,b)==a+b
    assert final_pool('B2',a,b)==b
    with pytest.raises(ValueError,match='UNSCORED_A'):
        final_pool('B2',a,a)
