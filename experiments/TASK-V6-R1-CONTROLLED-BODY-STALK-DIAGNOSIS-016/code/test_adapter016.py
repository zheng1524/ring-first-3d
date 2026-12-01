import numpy as np
import pytest
from adapter016 import audit_axial_rays, require_fit_role

def test_axial_depth_is_not_euclidean_range():
    K=np.array([[100.,0,49.5],[0,110.,39.5],[0,0,1.]])
    C=np.eye(4);C[:3,3]=[2,-1,3]
    uv=np.array([[49.5,39.5],[80.,65.]])
    z=np.array([10.,12.])
    result=audit_axial_rays(K,C,uv,z)
    assert result['projection_max_px']<1e-8
    assert result['axial_max_mm']<1e-8
    assert result['off_axis_range_minus_axial_mm']>0

def test_holdout_metadata_cannot_enter_predictor():
    require_fit_role(dict(role='FIT',id='raw_000001'))
    with pytest.raises(ValueError,match='HOLDOUT_OBSERVATION_FORBIDDEN'):
        require_fit_role(dict(role='HOLDOUT',id='raw_000002'))

def test_camera_direction_must_be_proper_rotation():
    K=np.eye(3);C=np.eye(4);C[0,0]=2
    with pytest.raises(ValueError,match='CAMERA_NOT_RIGID'):
        audit_axial_rays(K,C,np.array([[0.,0.]]),np.array([1.]))

def test_control_gt_and_holdout_arrays_blocked_before_io(monkeypatch,tmp_path):
    from adapter016 import guarded_numpy_loader
    gt=tmp_path/'private/TARGET.npz';held=tmp_path/'held.npz'
    def unexpected_io(*a,**kw):raise AssertionError('underlying IO was reached')
    loader=guarded_numpy_loader(unexpected_io,{str(held)},[tmp_path/'private'])
    for p in [gt,held]:
        with pytest.raises(ValueError,match='EVALUATION_INPUT_FORBIDDEN'):
            loader(p)
