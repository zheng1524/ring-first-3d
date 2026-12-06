import importlib.util
from pathlib import Path
import numpy as np

def module():
 p=Path(__file__).parents[1]/'code/sift_pose.py'
 assert p.exists(), 'RGB-only pose adapter has not been implemented'
 s=importlib.util.spec_from_file_location('sift_pose',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def test_essential_pose_recovers_nonplanar_scene():
 m=module();rng=np.random.default_rng(17);X=rng.uniform([-2,-1,5],[2,1,10],(100,3));K=np.array([[490.,0,319.5],[0,490,179.5],[0,0,1]])
 A=np.eye(4);B=np.eye(4);B[:3,3]=[1.,.1,0.]
 a=m.project(X,A,K)[0];b=m.project(X,B,K)[0]
 out=m.essential_pose(a,b,K)
 assert out['status']=='PASS'
 assert out['inliers']>=90
 assert np.dot(out['pose'][:3,3]/np.linalg.norm(out['pose'][:3,3]),B[:3,3]/np.linalg.norm(B[:3,3]))>.999

def test_zero_matches_are_failure():
 m=module();out=m.essential_pose(np.empty((0,2)),np.empty((0,2)),np.eye(3))
 assert out['status']=='INSUFFICIENT_MATCHES'
 assert out['pose'] is None

def test_scale_is_single_global_factor_and_A_origin():
 m=module();C=np.repeat(np.eye(4)[None],3,axis=0);C[:,0,3]=[2,3,5]
 out,s=m.metric_scale(C,0,[0,1],4.)
 assert s==4.
 np.testing.assert_allclose(out[:,0,3],[0,4,12])
 assert np.allclose(out[0],np.eye(4))

def test_seed_cannot_use_held_only_tracks():
 m=module();rng=np.random.default_rng(5);X=rng.uniform([-2,-1,5],[2,1,10],(100,3));K=np.array([[490.,0,319.5],[0,490,179.5],[0,0,1]]);C=np.eye(4);C[0,3]=1
 xy=np.full((500,2,2),np.nan);xy[::5,0]=m.project(X,np.eye(4),K)[0];xy[::5,1]=m.project(X,C,K)[0]
 assert hasattr(m,'training_seed'), 'training-only seed boundary missing'
 seed=m.training_seed(xy,[dict(i=0,j=1)],K)
 assert seed is None
