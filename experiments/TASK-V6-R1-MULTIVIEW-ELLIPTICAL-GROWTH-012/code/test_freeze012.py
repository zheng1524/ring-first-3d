import pytest

from freeze012 import validate_cohort, validate_result


def test_fixed_denominators_and_three_paired_arms():
    rows=[dict(index=i,group=f'group_{i}',configuration='004',arms={'B0':{},'B1':{},'B2':{}})
          for i in range(8)]
    rows.extend(dict(index=i,group='group_0',configuration=f'{i:03}',arms={'B0':{},'B1':{},'B2':{}})
                for i in range(8,11))
    validate_cohort(rows)
    with pytest.raises(ValueError,match='012_COHORT_CHANGED'):
        validate_cohort(rows[:-1])
    with pytest.raises(ValueError,match='PAIRED_ARMS'):
        validate_cohort([dict(rows[0],arms={'B0':{}})]+rows[1:])


def test_accepted_prediction_requires_a_fcl_pass_and_gt_blind_receipt():
    base=dict(status='ACCEPTED_CONNECTED_GROWTH',GT_read=False,HOLDOUT_used_for_selection=False)
    growth=dict(status='ACCEPTED_CONNECTED_GROWTH',selected_candidate=0,
                attempts=[dict(status='ACCEPTED',FCL={'status':'PASS'},generator={'generator_class':'BSplineSweep'})])
    validate_result(base,growth)
    with pytest.raises(ValueError,match='FINAL_FCL'):
        validate_result(base,dict(growth,attempts=[dict(growth['attempts'][0],FCL={'status':'FAIL'})]))
    with pytest.raises(ValueError,match='GT_OR_HOLDOUT'):
        validate_result(dict(base,GT_read=True),growth)
