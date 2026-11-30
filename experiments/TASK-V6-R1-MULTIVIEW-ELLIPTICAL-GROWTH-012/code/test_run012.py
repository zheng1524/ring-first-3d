import numpy as np
import pytest

import run012
from run012 import candidate_score, select_final_body, should_hard_stop, ROOT_LIMIT, A_PER_ROOT, perturbation_at, final_pool, fit_video_budget, contour_fallback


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


def test_severe_result_preserves_paired_p1_for_freeze(tmp_path,monkeypatch):
    monkeypatch.setattr(run012,'T12',tmp_path)
    item=dict(group='group',configuration='004')
    p1=dict(V=np.zeros((3,3)),F=np.array([[0,1,2]]),F_solid=np.array([[0,1,2]]))
    source=(item,None,None,None,p1,None,None)
    source_folder=tmp_path/'source';source_folder.mkdir()
    np.savez_compressed(source_folder/'P1.npz',**p1)
    receipt=dict(index=0,source_folder=str(source_folder),
                 SCREEN={'per_video':{'video':True},'severe':True})
    out=run012.severe_result('B0',source,receipt)
    with np.load(out/'P1.npz') as saved:
        assert np.array_equal(saved['V'],p1['V'])
    assert run012.sha(out/'P1.npz')==run012.sha(source_folder/'P1.npz')
    assert (out/'P2.npz').exists()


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


def test_growth_budget_counts_fit_videos_not_unused_cad_records():
    fit=dict(frames=[dict(case='used'),dict(case='used')],video_cads={'used':{},'unfit':{}})
    assert fit_video_budget(fit)==1200


def test_no_gradient_b2_reuses_exact_b1_prediction(tmp_path,monkeypatch):
    monkeypatch.setattr(run012,'T12',tmp_path)
    item=dict(group='g',configuration='004')
    b1=run012.folder_for('B1',item);b1.mkdir(parents=True)
    np.savez_compressed(b1/'P2.npz',V=np.ones((3,3)),F=np.array([[0,1,2]]),F_solid=np.array([[0,1,2]]))
    run012.save(b1/'RESULT.json',dict(status='ACCEPTED_CONNECTED_GROWTH',P2_sha256=run012.sha(b1/'P2.npz'),
                                        final_candidate_N=1,GT_read=False,HOLDOUT_used_for_selection=False))
    run012.save(b1/'GROWTH.json',dict(status='ACCEPTED_CONNECTED_GROWTH',selected_candidate=0,
                                        attempts=[dict(status='ACCEPTED',FCL={'status':'PASS'},
                                                       generator={'generator_class':'BSplineSweep'})]))
    out=run012.folder_for('B2',item);out.mkdir(parents=True)
    contour_fallback(item,dict(ANCHORS_sha256='abc'),out,dict(candidates=[],projection_calls_N=1),[],10.,1200.)
    result=run012.read(out/'RESULT.json')
    assert result['P2_sha256']==run012.sha(b1/'P2.npz')
    assert result['HERO_fallback']=='CONTOUR_ONLY_B1_EXACT_REUSE'
    assert run012.read(out/'GROWTH.json')['attempts'][0]['final_HERO']['status']=='NO_TRUSTED_LOCAL_GRADIENT'
