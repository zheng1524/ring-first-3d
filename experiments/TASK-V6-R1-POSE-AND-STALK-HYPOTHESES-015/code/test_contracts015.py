import numpy as np
from contracts015 import project_world, transform_points, visibility_class, fixed_depth_loss, diverse_points

def test_transform_once_preserves_projection():
    C=np.eye(4);C[2,3]=-10;K=np.array([[100.,0,50],[0,100,50],[0,0,1.]])
    M=np.array([[0.,-1,0,2],[1,0,0,3],[0,0,1,4],[0,0,0,1]])
    X=np.array([[1.,2,0],[-2,0,1]])
    assert np.allclose(project_world(X,K,C),project_world(transform_points(X,M),K,M@C))
    assert not np.allclose(project_world(transform_points(X,M),K,M@M@C),project_world(X,K,C))

def test_occluded_is_not_negative_outline():
    cls=visibility_class(np.array([3.,4,5,6,7]),np.array([8.,2,9,9,9]),np.array([9.,9,1,9,9]),np.array([False,False,False,True,False]),np.array([True]*4+[False]),np.array([True]*5))
    assert cls.tolist()==['EXPOSED_POLYP','OCCLUDED_BODY','OCCLUDED_RING','INSIDE_VISIBLE','EXPOSED_BACKGROUND']

def test_missing_fixed_depth_cannot_win():
    obs=np.array([2.,3.,4.]);a=np.array([2.1,3.1,4.1]);b=np.array([2.,3.,np.nan])
    assert fixed_depth_loss(obs,a)<fixed_depth_loss(obs,b)

def test_depth_source_constant_shift_cancels():
    obs=np.array([2.,3.,4.]);pred=np.array([5.,6.,7.])
    assert fixed_depth_loss(obs,pred,relative=True)<1e-10

def test_spatial_diversity_has_backside():
    X=np.array([[0.,0,1],[0,0,1.01],[0,0,-1],[1,0,0]])
    ids=diverse_points(X,3)
    assert 2 in ids and 3 in ids
