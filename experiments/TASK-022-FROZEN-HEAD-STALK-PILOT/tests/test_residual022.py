import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from residual022 import select_unexplained,incremental_depth_support
import numpy as np
class ResidualContracts(unittest.TestCase):
 def test_explained_cylindrical_head_is_not_stalk_seed(self):
  d=np.array([-2.,-.1,.1,.2,.4,.7]);conflict=np.array([False,False,False,False,False,True]);grow,seed=select_unexplained(d,conflict)
  np.testing.assert_array_equal(grow,[False,False,False,True,True,False]);np.testing.assert_array_equal(seed,[False,False,False,False,True,False])
 def test_volume_containment_without_first_hit_improvement_is_not_gain(self):
  b=np.array([5.,np.inf,5.,8.,5.]);t=np.array([4.,5.,3.,5.,4.9]);z=np.full(5,5.);normal=np.ones(5);wall=np.ones(5,bool);gain=incremental_depth_support(b,t,z,normal,wall)
  np.testing.assert_array_equal(gain,[False,True,False,True,False])
if __name__=='__main__':unittest.main()
