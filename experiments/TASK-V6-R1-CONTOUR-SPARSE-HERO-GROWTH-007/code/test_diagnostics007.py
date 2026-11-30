import numpy as np

def test_common_valid_keeps_fixed_denominator_and_both_gains_and_losses():
 from diagnostics007 import compare_valid
 a=dict(valid=np.array([True,True,False,False]),residual=np.array([1.,2.,np.inf,np.inf]))
 b=dict(valid=np.array([True,False,True,False]),residual=np.array([.5,np.inf,.2,np.inf]))
 r=compare_valid(a,b)
 assert r['fixed_N']==4 and r['common_valid_N']==1
 assert r['lost_N']==1 and r['gained_N']==1 and r['missing_both_N']==1
 assert r['common_P0_MAE_mm']==1 and r['common_final_MAE_mm']==.5
 assert r['final_missing_N']==2

def test_no_common_rays_reports_null_not_zero_error():
 from diagnostics007 import compare_valid
 a=dict(valid=np.array([True,False]),residual=np.array([1.,np.inf]));b=dict(valid=np.array([False,True]),residual=np.array([np.inf,2.]))
 r=compare_valid(a,b)
 assert r['common_P0_MAE_mm'] is None and r['common_final_MAE_mm'] is None
 assert r['fixed_N']==2 and r['common_valid_N']==0
