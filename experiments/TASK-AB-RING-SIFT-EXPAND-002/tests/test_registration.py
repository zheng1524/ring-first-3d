import importlib.util,sys
from pathlib import Path
import numpy as np

def module():
 p=Path(__file__).parents[1]/'code/registration.py'
 assert p.exists(), 'registration display adapter missing'
 sys.path.insert(0,str(p.parent));s=importlib.util.spec_from_file_location('registration',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def test_surface_camera_placement_is_one_rigid_transform():
 m=module();V=np.array([[1.,2,3],[4,5,6]]);C=np.eye(4);C[:3,3]=[2,-1,4]
 placed=m.place(V,C)
 np.testing.assert_array_equal(placed,V+[2,-1,4])
 np.testing.assert_allclose(m.place(placed,np.linalg.inv(C)),V)

def test_common_bounds_are_shared_and_cubic():
 m=module();lo,hi=m.cubic_bounds([np.array([[0.,0,0],[10,2,3]]),np.array([[-5.,-2,7.]])])
 assert np.all(lo<=[-5,-2,0]) and np.all(hi>=[10,2,7])
 np.testing.assert_allclose(hi-lo,np.repeat((hi-lo)[0],3))

def test_section_uses_same_absolute_plane_for_both_methods():
 m=module();V=np.array([[0.,-1,0],[2,1,0],[0,1,2]]);F=np.array([[0,1,2]])
 segments=m.section_segments(V,F,0.)
 assert len(segments)==1
 np.testing.assert_allclose(segments[:,:,1],0.)
 shifted=V+[0,3,0]
 assert len(m.section_segments(shifted,F,0.))==0
