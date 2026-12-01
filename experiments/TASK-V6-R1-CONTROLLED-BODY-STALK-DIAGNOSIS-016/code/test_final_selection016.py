from final_selection016 import select_fixed

def test_original_body_preference_and_one_factor_switch():
    body=dict(id='body',arm='BODY014',local=dict(after_px=1.73),rank_hero=1.)
    stalk=dict(id='stalk',arm='VISIBLE014',local=dict(after_px=1.68),rank_hero=2.)
    assert select_fixed([body,stalk])['id']=='body'
    assert select_fixed([body,stalk],0.)['id']=='stalk'

def test_switch_not_a_thin_rod_fix():
    body=dict(id='body',arm='BODY014',local=dict(after_px=3.36),rank_hero=1.)
    rod=dict(id='rod',arm='EXPANDED',local=dict(after_px=2.95),rank_hero=2.)
    assert select_fixed([body,rod])['id']==select_fixed([body,rod],0.)['id']=='rod'
